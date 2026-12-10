"""Local single-user dataset API. Do not expose publicly without auth and isolation."""

from __future__ import annotations

import csv
import json
import math
import numbers
import os
import re
import shutil
import uuid
import zipfile
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from typing import Annotated, Literal

import pandas as pd
import xlsxwriter
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.app.agent import WorkflowRequest, execute_ai_workflow
from backend.app.ai_provider import provider_state
from backend.app.analysis_tools import (
    SCHEMAS,
    CleanArgs,
    ToolError,
    clean_frame,
    run_tool,
)
from backend.app.config import setting_list
from backend.app.excel_report import build_report
from backend.app.fields import field_role
from backend.app.gemini_provider import ResilientProvider
from backend.app.insights import discover
from backend.app.knowledge import retrieve
from backend.app.power_bi import advise

STORE_ROOT = Path(os.environ.get("ANALYST_DATA_DIR", Path(__file__).resolve().parents[1] / ".data"))
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLUMNS = 100
MAX_CELLS = 1_000_000
PREVIEW_ROWS = 10
MAX_GROUPS = 10
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ].*)?$")

app = FastAPI(title="The Analyst AI local API", version="0.1.0")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=setting_list("ANALYST_TRUSTED_HOSTS", ["localhost", "127.0.0.1", "testserver"]))
app.add_middleware(
    CORSMiddleware,
    allow_origins=setting_list("ANALYST_ALLOWED_ORIGINS", []),
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


class AnalysisRequest(BaseModel):
    sheet: str | None = None
    group_by: str
    operation: Literal["count", "sum", "mean"]
    metric: str | None = None


class ToolRequest(BaseModel):
    sheet: str | None = None
    tool: str
    parameters: dict = {}


class InsightRequest(BaseModel):
    sheet: str | None = None
    metric: str | None = None
    group_by: str | None = None
    date_column: str | None = None


class ReportRequest(InsightRequest):
    metric: str
    include_data: bool = True


class CleanExportRequest(BaseModel):
    sheet: str | None = None
    parameters: dict
    expected_rows_after: int
    confirm: bool = False
    reason: str = Field(default="User confirmed duplicate removal after preview", max_length=200)


def _dataset_dir(dataset_id: str) -> Path:
    try:
        safe_id = str(uuid.UUID(dataset_id))
    except ValueError as exc:
        raise HTTPException(404, "Dataset not found") from exc
    path = STORE_ROOT / safe_id
    if not (path / "meta.json").is_file():
        raise HTTPException(404, "Dataset not found")
    return path


def _metadata(dataset_id: str) -> tuple[Path, dict]:
    path = _dataset_dir(dataset_id)
    return path, json.loads((path / "meta.json").read_text(encoding="utf-8"))


def _validate_xlsx(path: Path) -> list[str]:
    try:
        with zipfile.ZipFile(path) as archive:
            files = archive.infolist()
            if len(files) > 2_000 or sum(item.file_size for item in files) > MAX_UNCOMPRESSED_BYTES:
                raise ValueError("Workbook is too large after decompression")
            if any(item.flag_bits & 1 for item in files):
                raise ValueError("Encrypted workbooks are not supported")
            if any(item.file_size > max(item.compress_size, 1) * 500 for item in files):
                raise ValueError("Workbook compression ratio exceeds the safety limit")
            if "[Content_Types].xml" not in archive.namelist():
                raise ValueError("This is not an XLSX workbook")
        book = load_workbook(path, read_only=True, data_only=True, keep_links=False)
        try:
            if not book.sheetnames:
                raise ValueError("Workbook has no sheets")
            return book.sheetnames
        finally:
            book.close()
    except (zipfile.BadZipFile, InvalidFileException, KeyError, OSError) as exc:
        raise ValueError("Invalid XLSX workbook") from exc


def _rows_to_frame(rows: list[list[object]]) -> pd.DataFrame:
    if not rows:
        raise ValueError("The selected sheet has no header row")
    header_row, confidence = _detect_header(rows)
    inferred = header_row is None
    if inferred:
        first_data = next((index for index, row in enumerate(rows) if any(value not in (None, "") for value in row)), 0)
        width = min(max((len(row) for row in rows[first_data : first_data + 5]), default=0), MAX_COLUMNS)
        if not width:
            raise ValueError("The selected sheet contains no tabular data")
        headers = [f"Column {index + 1}" for index in range(width)]
        values_start = first_data
        header_row = first_data
    else:
        headers = [str(value).strip() if value is not None else "" for value in rows[header_row]]
        values_start = header_row + 1
    while headers and not headers[-1]:
        headers.pop()
    if not headers or len(headers) > MAX_COLUMNS or not any(headers):
        raise ValueError("Use 1–100 column headers")
    duplicate_headers: list[str] = []
    seen_headers: set[str] = set()
    for index, header in enumerate(headers):
        if not header:
            continue
        base = header
        suffix = 2
        while header in seen_headers:
            header = f"{base} ({suffix})"
            suffix += 1
        if header != base:
            duplicate_headers.append(header)
        headers[index] = header
        seen_headers.add(header)
    unnamed: list[str] = []
    for index, header in enumerate(headers):
        if header:
            continue
        base = f"Unnamed {index + 1}"
        alias = base
        suffix = 2
        while alias in headers:
            alias = f"{base} ({suffix})"
            suffix += 1
        headers[index] = alias
        unnamed.append(alias)
    width = len(headers)
    values: list[list[object]] = []
    for row in rows[values_start:]:
        if any(value not in (None, "") for value in row[width:]):
            raise ValueError("Data extends beyond the header columns")
        trimmed = list(row[:width]) + [None] * max(0, width - len(row))
        values.append(trimmed)
        if len(values) > MAX_ROWS or len(values) * width > MAX_CELLS:
            raise ValueError("Dataset exceeds the row or cell limit")
    # Remove only trailing empty spreadsheet rows; preserve blank rows within data.
    while values and all(value in (None, "") for value in values[-1]):
        values.pop()
    frame = pd.DataFrame(values, columns=headers)
    frame.attrs["unnamed_headers"] = unnamed
    frame.attrs["structure"] = {"header_row": header_row + 1, "skipped_leading_rows": values_start if inferred else header_row, "header_confidence": confidence, "inferred_headers": inferred, "duplicate_header_aliases": duplicate_headers}
    for column in frame.columns:
        series = frame[column].map(lambda value: None if value is None or str(value).strip() == "" else value)
        nonempty = series.dropna()
        if nonempty.empty:
            frame[column] = series
            continue
        if nonempty.map(lambda value: isinstance(value, (date, datetime))).all():
            frame[column] = pd.to_datetime(series, errors="coerce")
            continue
        if nonempty.map(lambda value: isinstance(value, str) and bool(ISO_DATE.match(value))).all():
            parsed = pd.to_datetime(nonempty, errors="coerce")
            if parsed.notna().all():
                frame[column] = pd.to_datetime(series, errors="coerce")
                continue
        if nonempty.map(lambda value: isinstance(value, str) and bool(re.match(r"^[+-]?0\d", value))).any():
            frame[column] = series
            continue
        numeric = pd.to_numeric(nonempty, errors="coerce")
        if numeric.notna().all():
            if not numeric.map(math.isfinite).all():
                raise ValueError("Non-finite numeric values are not supported")
            frame[column] = pd.to_numeric(series, errors="coerce")
        else:
            frame[column] = series
    return frame


def _detect_header(rows: list[list[object]]) -> tuple[int | None, str]:
    """Pick a plausible table header in the first 20 rows; never use report titles as columns."""
    best: tuple[float, int] | None = None
    for index, row in enumerate(rows[:20]):
        cells = list(row)
        while cells and cells[-1] in (None, ""):
            cells.pop()
        if not 1 <= len(cells) <= MAX_COLUMNS:
            continue
        labels = [str(value).strip() for value in cells if value not in (None, "")]
        if not labels:
            continue
        text_ratio = sum(isinstance(value, str) and not str(value).strip().replace(".", "", 1).isdigit() for value in cells if value not in (None, "")) / len(labels)
        if text_ratio < 0.7:
            continue
        following = next((next_row for next_row in rows[index + 1 : index + 4] if any(value not in (None, "") for value in next_row)), None)
        if following is None:
            continue
        filled = sum(value not in (None, "") for value in following[: len(cells)])
        beyond = any(value not in (None, "") for value in following[len(cells) :])
        if beyond or filled < max(1, len(cells) // 2):
            continue
        score = len(labels) + filled / len(cells) + (1 if index + 1 < len(rows) and rows[index + 1] is following else 0)
        if best is None or score > best[0]:
            best = score, index
    if best is None:
        return None, "low"
    return best[1], "high" if best[0] >= 3 else "medium"


def _load_frame(path: Path, meta: dict, sheet: str | None) -> tuple[pd.DataFrame, str | None]:
    if meta["format"] == "csv":
        if sheet:
            raise ValueError("CSV files do not have sheets")
        try:
            with (path / "original.csv").open("rb") as raw:
                encoding = "utf-16" if raw.read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
            with (path / "original.csv").open("r", encoding=encoding, newline="") as source:
                sample = source.read(64 * 1024)
                source.seek(0)
                candidates = [line for line in sample.splitlines()[:20] if line.strip()]
                delimiter = ","
                if candidates:
                    # Report preambles need not use the same delimiter as the table.
                    for index in range(min(6, len(candidates))):
                        try:
                            delimiter = csv.Sniffer().sniff("\n".join(candidates[index:]), delimiters=",;\t").delimiter
                            break
                        except csv.Error:
                            continue
                rows = []
                for row in csv.reader(source, delimiter=delimiter):
                    rows.append(row)
                    if len(rows) > MAX_ROWS + 25 or len(rows) * max(len(row), 1) > MAX_CELLS:
                        raise ValueError("Dataset exceeds the row or cell limit")
        except (UnicodeError, csv.Error) as exc:
            raise ValueError("Use a valid UTF-8 or UTF-16 CSV file with supported field sizes") from exc
        return _rows_to_frame(rows), None
    if sheet and sheet not in meta["sheets"]:
        raise ValueError("Sheet not found in workbook")
    book = load_workbook(path / "original.xlsx", read_only=True, data_only=True, keep_links=False)
    try:
        chosen = sheet
        if chosen is None:
            ranked: list[tuple[float, str]] = []
            for name in meta["sheets"]:
                sample = [list(row) for row in book[name].iter_rows(max_row=25, values_only=True)]
                header_index, confidence = _detect_header(sample)
                header_width = sum(value not in (None, "") for value in sample[header_index]) if header_index is not None else 0
                ranked.append((header_width * 2 + (2 if confidence == "high" else 1 if confidence == "medium" else 0), name))
            chosen = max(ranked, key=lambda item: item[0])[1]
        ws = book[chosen]
        if ws.max_row > MAX_ROWS + 25 or ws.max_column > MAX_COLUMNS:
            raise ValueError("Dataset exceeds the row or column limit")
        rows: list[list[object]] = []
        for row in ws.iter_rows(values_only=True):
            rows.append(list(row))
            if len(rows) * max(len(row), 1) > MAX_CELLS:
                raise ValueError("Dataset exceeds the cell limit")
        return _rows_to_frame(rows), chosen
    finally:
        book.close()


def _value(value: object) -> str | float | int | None:
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, numbers.Integral):
        return int(value)
    if isinstance(value, numbers.Real):
        if not math.isfinite(value):
            raise HTTPException(422, "Calculation exceeds the supported numerical range")
        return float(value)
    return str(value)


def _profile(dataset_id: str, name: str, sheets: list[str], frame: pd.DataFrame, sheet: str | None) -> dict:
    columns = []
    warnings = [{"kind": "unnamed_header", "column": name, "count": 1} for name in frame.attrs.get("unnamed_headers", [])]
    for column in frame.columns:
        values = frame[column]
        is_number = pd.api.types.is_numeric_dtype(values)
        kind = "number" if is_number else "date" if pd.api.types.is_datetime64_any_dtype(values) else "text"
        nonempty = values.dropna()
        mixed_count = 0
        if kind == "text" and not nonempty.empty:
            numeric = pd.to_numeric(nonempty, errors="coerce")
            if 0 < numeric.notna().sum() < len(nonempty):
                mixed_count = int(min(numeric.notna().sum(), numeric.isna().sum()))
                warnings.append({"kind": "mixed_types", "column": column, "count": mixed_count})
        columns.append({
            "name": column,
            "role": field_role(column, values),
            "type": kind,
            "missing_count": int(values.isna().sum()),
            "unique_count": int(values.nunique(dropna=True)),
            "min": _value(values.min()) if is_number and not nonempty.empty else None,
            "max": _value(values.max()) if is_number and not nonempty.empty else None,
            "mean": _value(values.mean()) if is_number and not nonempty.empty else None,
        })
    missing_cells = int(frame.isna().sum().sum())
    duplicate_rows = int(frame.duplicated().sum())
    structure = frame.attrs.get("structure", {})
    if structure.get("inferred_headers"):
        warnings.append({"kind": "inferred_header", "count": 1})
    if structure.get("skipped_leading_rows"):
        warnings.append({"kind": "leading_metadata", "count": structure["skipped_leading_rows"]})
    if missing_cells:
        warnings.append({"kind": "missing", "count": missing_cells})
    if duplicate_rows:
        warnings.append({"kind": "duplicate", "count": duplicate_rows})
    for column in frame:
        if not pd.api.types.is_object_dtype(frame[column]) or frame[column].nunique(dropna=True) > 30:
            continue
        values = frame[column].dropna().astype(str)
        variants = values.groupby(values.str.strip().str.casefold()).nunique()
        inconsistent = int((variants > 1).sum())
        if inconsistent:
            warnings.append({"kind": "inconsistent_categories", "column": column, "count": inconsistent})
    return {
        "id": dataset_id,
        "name": name,
        "sheets": sheets,
        "sheet": sheet,
        "row_count": len(frame),
        "column_count": len(frame.columns),
        "missing_cells": missing_cells,
        "duplicate_rows": duplicate_rows,
        "columns": columns,
        "warnings": warnings,
        "preview": [[_value(value) for value in row] for row in frame.head(PREVIEW_ROWS).itertuples(index=False, name=None)],
        "structure": structure,
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/datasets", status_code=201)
async def upload_dataset(file: Annotated[UploadFile, File()]) -> dict:
    name = "".join(char for char in Path(file.filename or "").name if char.isprintable())[:180]
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".csv", ".xlsx"}:
        raise HTTPException(415, "Only CSV and XLSX files are supported")
    dataset_id = str(uuid.uuid4())
    path = STORE_ROOT / dataset_id
    path.mkdir(parents=True, exist_ok=False)
    target = path / f"original{suffix}"
    try:
        size = 0
        with target.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "File exceeds the 10 MB limit")
                output.write(chunk)
        if not size:
            raise ValueError("File is empty")
        sheets = _validate_xlsx(target) if suffix == ".xlsx" else []
        meta = {"name": name, "format": suffix[1:], "sheets": sheets}
        frame, sheet = _load_frame(path, meta, None)
        profile = _profile(dataset_id, name, sheets, frame, sheet)
        (path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        return profile
    except (ValueError, UnicodeError, csv.Error) as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        await file.close()
        if not (path / "meta.json").exists():
            shutil.rmtree(path, ignore_errors=True)


@app.get("/datasets/{dataset_id}")
def get_dataset(dataset_id: str, sheet: str | None = Query(default=None)) -> dict:
    path, meta = _metadata(dataset_id)
    try:
        frame, chosen = _load_frame(path, meta, sheet)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _profile(dataset_id, meta["name"], meta["sheets"], frame, chosen)


@app.get("/datasets/{dataset_id}/original")
def download_original(dataset_id: str) -> FileResponse:
    path, meta = _metadata(dataset_id)
    return FileResponse(path / f"original.{meta['format']}", filename=meta["name"])


@app.delete("/datasets/{dataset_id}", status_code=204)
def delete_dataset(dataset_id: str) -> None:
    path = _dataset_dir(dataset_id)
    shutil.rmtree(path)


@app.post("/datasets/{dataset_id}/analyze")
def analyze_dataset(dataset_id: str, request: AnalysisRequest) -> dict:
    path, meta = _metadata(dataset_id)
    try:
        frame, sheet = _load_frame(path, meta, request.sheet)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if request.group_by not in frame.columns:
        raise HTTPException(422, "Group column not found")
    if request.operation != "count":
        if request.metric not in frame.columns or not pd.api.types.is_numeric_dtype(frame[request.metric]):
            raise HTTPException(422, "Choose a numeric metric column")
        if request.metric == request.group_by:
            raise HTTPException(422, "Metric and group columns must differ")
    grouped = frame.groupby(request.group_by, dropna=False, sort=False)
    if request.operation == "count":
        series = grouped.size()
    elif request.operation == "sum":
        series = grouped[request.metric].sum(min_count=1)
    else:
        series = grouped[request.metric].mean()
    series = series.dropna().sort_values(ascending=False)
    top = series.head(MAX_GROUPS)
    rows = [{"group": "(missing)" if pd.isna(group) else str(group), "value": _value(value)} for group, value in top.items()]
    return {
        "dataset_id": dataset_id,
        "sheet": sheet,
        "group_by": request.group_by,
        "metric": request.metric if request.operation != "count" else None,
        "operation": request.operation,
        "rows": rows,
        "total_groups": len(series),
        "truncated": len(series) > MAX_GROUPS,
        "source_rows": len(frame),
        "used_rows": int(frame[request.metric].notna().sum()) if request.operation != "count" else len(frame),
    }


@app.get("/analysis/tools")
def list_analysis_tools() -> dict:
    return {"tools": [{"name": name, "parameters": schema.model_json_schema()} for name, schema in SCHEMAS.items()]}


@app.post("/datasets/{dataset_id}/tools")
def execute_analysis_tool(dataset_id: str, request: ToolRequest) -> dict:
    path, meta = _metadata(dataset_id)
    try:
        frame, sheet = _load_frame(path, meta, request.sheet)
        result = run_tool(frame, request.tool, request.parameters)
    except (ValueError, ToolError) as exc:
        raise HTTPException(422, str(exc)) from exc
    result["provenance"].update({"dataset_id": dataset_id, "sheet": sheet})
    return result


@app.get("/knowledge/search")
def search_knowledge(q: str = Query(min_length=2, max_length=200)) -> dict:
    return {"topics": retrieve(q)}


@app.get("/ai/status")
def ai_status() -> dict:
    state = provider_state()
    return {**state, "message": "AI provider is configured; each request needs explicit consent." if state["calls_enabled"] else "AI provider is unavailable; local analysis remains available."}


@app.post("/datasets/{dataset_id}/workflow")
async def run_analysis_workflow(dataset_id: str, request: WorkflowRequest) -> dict:
    path, meta = _metadata(dataset_id)
    try:
        frame, sheet = _load_frame(path, meta, request.sheet)
        status = provider_state()
        provider = ResilientProvider() if request.consent_external_ai and status["calls_enabled"] else None
        output = await execute_ai_workflow(frame, request, provider, status["model"])
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    for item in output["evidence"]:
        item["provenance"].update({"dataset_id": dataset_id, "sheet": sheet})
    return output


@app.post("/datasets/{dataset_id}/insights")
def dataset_insights(dataset_id: str, request: InsightRequest) -> dict:
    path, meta = _metadata(dataset_id)
    try:
        frame, chosen = _load_frame(path, meta, request.sheet)
        findings = discover(frame, metric=request.metric, group_by=request.group_by, date_column=request.date_column)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"dataset_id": dataset_id, "sheet": chosen, "findings": findings, "method": "deterministic rules; no AI provider or causal inference"}


@app.post("/datasets/{dataset_id}/report.xlsx")
def create_analytical_report(dataset_id: str, request: ReportRequest) -> StreamingResponse:
    path, meta = _metadata(dataset_id)
    try:
        frame, chosen = _load_frame(path, meta, request.sheet)
        output = build_report(frame, source_name=meta["name"], source_sheet=chosen, metric=request.metric, group_by=request.group_by, date_column=request.date_column, include_data=request.include_data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": 'attachment; filename="analyst-analysis.xlsx"'})


@app.get("/datasets/{dataset_id}/power-bi")
def power_bi_guidance(dataset_id: str, sheet: str | None = Query(default=None), metric: str | None = Query(default=None)) -> dict:
    path, meta = _metadata(dataset_id)
    try:
        frame, chosen = _load_frame(path, meta, sheet)
        result = advise(frame, metric)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"dataset_id": dataset_id, "sheet": chosen, **result}


@app.post("/datasets/{dataset_id}/cleaned.xlsx")
def export_cleaned_dataset(dataset_id: str, request: CleanExportRequest) -> StreamingResponse:
    """Export an explicitly confirmed derived workbook; never overwrite the original."""
    if not request.confirm:
        raise HTTPException(422, "Confirm the cleaning preview before export")
    path, meta = _metadata(dataset_id)
    try:
        frame, chosen = _load_frame(path, meta, request.sheet)
        preview = run_tool(frame, "clean_dataset", request.parameters)["result"]
        if preview["rows_after"] != request.expected_rows_after:
            raise HTTPException(409, "Cleaning preview changed; review it again")
        args = CleanArgs.model_validate(request.parameters)
        cleaned = clean_frame(frame, args)
        if cleaned.empty:
            raise HTTPException(422, "Cleaning would leave no data rows")
    except (ValueError, ToolError) as exc:
        raise HTTPException(422, str(exc)) from exc
    output = BytesIO()
    book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
    try:
        heading = book.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#17324D"})
        date_format = book.add_format({"num_format": "yyyy-mm-dd hh:mm"})
        sheet = book.add_worksheet("Cleaned data")
        sheet.freeze_panes(1, 0)
        for col, name in enumerate(cleaned.columns):
            sheet.write_string(0, col, str(name), heading)
        for row_index, record in enumerate(cleaned.itertuples(index=False, name=None), start=1):
            for col, value in enumerate(record):
                if pd.isna(value):
                    continue
                if isinstance(value, (pd.Timestamp, datetime, date)):
                    stamp = pd.Timestamp(value)
                    if stamp.tzinfo is not None:
                        stamp = stamp.tz_convert("UTC").tz_localize(None)
                    sheet.write_datetime(row_index, col, stamp, date_format)
                elif isinstance(value, numbers.Real):
                    number = float(value)
                    if not math.isfinite(number):
                        raise HTTPException(422, "Non-finite values cannot be exported")
                    sheet.write_number(row_index, col, number)
                else:
                    sheet.write_string(row_index, col, str(value))
        summary = book.add_worksheet("Cleaning summary")
        summary_rows = [
            ("Source file", meta["name"]), ("Source sheet", chosen or "CSV"),
            ("Rows before cleaning", preview["rows_before"]),
            ("Rows after cleaning", preview["rows_after"]),
            ("Rows removed", preview["removed_rows"]),
            ("Remove duplicates", "Yes" if args.drop_duplicates else "No"),
            ("Drop missing in", ", ".join(args.drop_missing_in) or "None"),
            ("Reason", request.reason),
            ("Exact filters", str([item.model_dump() for item in args.filters])),
            ("Scope", "Parsed values only; source workbook features are not copied"),
        ]
        for row_index, (label, value) in enumerate(summary_rows):
            summary.write_string(row_index, 0, label, heading)
            if isinstance(value, int):
                summary.write_number(row_index, 1, value)
            else:
                summary.write_string(row_index, 1, str(value))
        summary.set_column(0, 0, 23)
        summary.set_column(1, 1, 85)
    finally:
        book.close()
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": 'attachment; filename="analyst-cleaned.xlsx"'})


@app.post("/datasets/{dataset_id}/cleaned", status_code=201)
def create_cleaned_dataset(dataset_id: str, request: CleanExportRequest) -> dict:
    """Create a separate, analyzable copy from a confirmed cleaning preview."""
    if not request.confirm:
        raise HTTPException(422, "Confirm the cleaning preview before creating a copy")
    path, meta = _metadata(dataset_id)
    try:
        frame, _ = _load_frame(path, meta, request.sheet)
        args = CleanArgs.model_validate(request.parameters)
        preview = run_tool(frame, "clean_dataset", request.parameters)["result"]
        if preview["rows_after"] != request.expected_rows_after:
            raise HTTPException(409, "Cleaning preview changed; review it again")
        cleaned = clean_frame(frame, args)
    except (ValueError, ToolError) as exc:
        raise HTTPException(422, str(exc)) from exc
    new_id = str(uuid.uuid4())
    destination = STORE_ROOT / new_id
    destination.mkdir(parents=True, exist_ok=False)
    try:
        workbook = xlsxwriter.Workbook(str(destination / "original.xlsx"), {"strings_to_formulas": False, "strings_to_urls": False})
        try:
            sheet = workbook.add_worksheet("Cleaned data")
            for column, name in enumerate(cleaned.columns):
                sheet.write_string(0, column, str(name))
            for row_number, record in enumerate(cleaned.itertuples(index=False, name=None), start=1):
                for column, value in enumerate(record):
                    if pd.isna(value):
                        continue
                    if isinstance(value, (pd.Timestamp, datetime, date)):
                        stamp = pd.Timestamp(value)
                        if stamp.tzinfo is not None:
                            stamp = stamp.tz_convert("UTC").tz_localize(None)
                        sheet.write_datetime(row_number, column, stamp.to_pydatetime())
                    elif isinstance(value, numbers.Real):
                        sheet.write_number(row_number, column, float(value))
                    else:
                        sheet.write_string(row_number, column, str(value))
        finally:
            workbook.close()
        new_meta = {"name": f"Cleaned {meta['name']}", "format": "xlsx", "sheets": ["Cleaned data"], "source_dataset_id": dataset_id, "cleaning": {"reason": request.reason, "parameters": args.model_dump(), "rows_before": len(frame), "rows_after": len(cleaned)}}
        parsed, selected = _load_frame(destination, new_meta, "Cleaned data")
        profile = _profile(new_id, new_meta["name"], new_meta["sheets"], parsed, selected)
        (destination / "meta.json").write_text(json.dumps(new_meta), encoding="utf-8")
        return profile
    finally:
        if not (destination / "meta.json").exists():
            shutil.rmtree(destination, ignore_errors=True)


@app.get("/datasets/{dataset_id}/export.xlsx")
def export_dataset(dataset_id: str, sheet: str | None = Query(default=None)) -> StreamingResponse:
    """Export parsed values into a new workbook; source formulas/features are not copied."""
    path, meta = _metadata(dataset_id)
    try:
        frame, chosen = _load_frame(path, meta, sheet)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    output = BytesIO()
    book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
    try:
        heading = book.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#17324D"})
        date_format = book.add_format({"num_format": "yyyy-mm-dd hh:mm"})
        data = book.add_worksheet("Data")
        data.freeze_panes(1, 0)
        for col, name in enumerate(frame.columns):
            data.write_string(0, col, name, heading)
        for row_index, record in enumerate(frame.itertuples(index=False, name=None), start=1):
            for col, value in enumerate(record):
                if pd.isna(value):
                    continue
                if isinstance(value, (pd.Timestamp, datetime, date)):
                    stamp = pd.Timestamp(value)
                    if stamp.tzinfo is not None:
                        stamp = stamp.tz_convert("UTC").tz_localize(None)
                    data.write_datetime(row_index, col, stamp, date_format)
                elif isinstance(value, numbers.Real):
                    number = float(value)
                    if not math.isfinite(number):
                        raise HTTPException(422, "Non-finite values cannot be exported")
                    data.write_number(row_index, col, number)
                else:
                    data.write_string(row_index, col, str(value))
        summary = book.add_worksheet("Summary")
        facts = [
            ("Source file", meta["name"]), ("Source sheet", chosen or "CSV"),
            ("Rows", len(frame)), ("Columns", len(frame.columns)),
            ("Missing cells", int(frame.isna().sum().sum())),
            ("Duplicate rows", int(frame.duplicated().sum())),
            ("Export method", "Parsed values only; original workbook features and formulas are not preserved"),
            ("Date handling", "Timezone-aware dates, if present, are written in UTC"),
        ]
        for index, (label, value) in enumerate(facts):
            summary.write_string(index, 0, label, heading)
            if isinstance(value, int):
                summary.write_number(index, 1, value)
            else:
                summary.write_string(index, 1, value)
        summary.set_column(0, 0, 23)
        summary.set_column(1, 1, 85)
    finally:
        book.close()
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": 'attachment; filename="analyst-report.xlsx"'})
