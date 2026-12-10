"""New analytical workbook from parsed values and validated computations."""

from __future__ import annotations

import math
import numbers
from datetime import date, datetime
from io import BytesIO

import pandas as pd
import xlsxwriter

from backend.app.analysis_tools import run_tool
from backend.app.insights import discover


def build_report(frame: pd.DataFrame, *, source_name: str, source_sheet: str | None, metric: str, group_by: str | None, date_column: str | None, include_data: bool) -> BytesIO:
    if metric not in frame or not pd.api.types.is_numeric_dtype(frame[metric]):
        raise ValueError("Select a numeric metric")
    if group_by and (group_by not in frame or group_by == metric):
        raise ValueError("Select a different group column")
    if date_column and (date_column not in frame or not pd.api.types.is_datetime64_any_dtype(frame[date_column])):
        raise ValueError("Select a parsed date column")
    summary = run_tool(frame, "describe_column", {"column": metric})["result"]
    quality = run_tool(frame, "check_data_quality")["result"]
    grouped = run_tool(frame, "group_and_aggregate", {"group_by": group_by, "metric": metric, "operation": "sum"})["result"] if group_by else None
    trend = run_tool(frame, "analyze_trends", {"date_column": date_column, "metric": metric, "operation": "sum"})["result"] if date_column else None
    findings = discover(frame, metric=metric, group_by=group_by, date_column=date_column)
    output = BytesIO()
    book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
    try:
        title = book.add_format({"bold": True, "font_size": 16, "font_color": "#A61E25"})
        head = book.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#17324D"})
        number_format = book.add_format({"num_format": "#,##0.00"})
        date_format = book.add_format({"num_format": "yyyy-mm-dd hh:mm"})

        def safe(cell_sheet, row: int, col: int, value) -> None:
            if value is None or pd.isna(value):
                return
            if isinstance(value, (pd.Timestamp, datetime, date)):
                stamp = pd.Timestamp(value)
                if stamp.tzinfo is not None:
                    stamp = stamp.tz_convert("UTC").tz_localize(None)
                cell_sheet.write_datetime(row, col, stamp, date_format)
            elif isinstance(value, numbers.Real):
                number = float(value)
                if not math.isfinite(number):
                    raise ValueError("Non-finite values cannot be exported")
                cell_sheet.write_number(row, col, number, number_format)
            else:
                cell_sheet.write_string(row, col, str(value))

        overview = book.add_worksheet("Overview")
        overview.write_string(0, 0, "The Analyst AI — Analytical report", title)
        context = [
            ("Source file", source_name), ("Source sheet", source_sheet or "CSV"),
            ("Metric", metric), ("Source rows", len(frame)),
            ("Metric values used", summary["non_missing"]),
            ("Missing metric values", summary["missing"]),
            ("Sum", summary.get("sum")), ("Mean", summary.get("mean")),
            ("Median", summary.get("median")), ("Minimum", summary.get("min")),
            ("Maximum", summary.get("max")),
            ("Method", "Parsed source values; blank numeric values excluded from metric calculations"),
            ("Limitations", "Units, business meaning, and causal explanations require independent confirmation"),
            ("Workbook fidelity", "Source formulas, formatting, macros, and unsupported features are not copied"),
        ]
        for row, (label, value) in enumerate(context, start=2):
            overview.write_string(row, 0, label, head)
            safe(overview, row, 1, value)
        overview.set_column(0, 0, 25)
        overview.set_column(1, 1, 90)

        q = book.add_worksheet("Data quality")
        q.write_row(0, 0, ["Column", "Missing values"], head)
        for row, (column, count) in enumerate(quality["missing_by_column"].items(), start=1):
            safe(q, row, 0, column)
            safe(q, row, 1, count)
        q.write_string(len(frame.columns) + 2, 0, "Exact duplicate rows")
        safe(q, len(frame.columns) + 2, 1, quality["duplicate_rows"])
        q.freeze_panes(1, 0)
        q.autofilter(0, 0, len(frame.columns), 1)
        q.set_column(0, 0, 35)

        if grouped:
            ws = book.add_worksheet("Group summary")
            ws.write_row(0, 0, [group_by, f"Sum of {metric}"], head)
            for row, item in enumerate(grouped["groups"], start=1):
                safe(ws, row, 0, item["group"])
                safe(ws, row, 1, item["value"])
            ws.freeze_panes(1, 0)
            ws.set_column(0, 0, 35)
            if grouped["groups"]:
                chart = book.add_chart({"type": "bar"})
                last = min(len(grouped["groups"]), 10)
                chart.add_series({"name": f"Sum of {metric}", "categories": ["Group summary", 1, 0, last, 0], "values": ["Group summary", 1, 1, last, 1]})
                chart.set_title({"name": f"Top groups by {metric}"})
                ws.insert_chart(1, 3, chart)

        if trend:
            ws = book.add_worksheet("Monthly trend")
            ws.write_row(0, 0, ["Populated month", f"Sum of {metric}", "Growth percent"], head)
            for row, item in enumerate(trend["periods"], start=1):
                safe(ws, row, 0, item["period"])
                safe(ws, row, 1, item["value"])
                safe(ws, row, 2, item["growth_percent"])
            ws.freeze_panes(1, 0)
            ws.set_column(0, 0, 20)
            if trend["periods"]:
                chart = book.add_chart({"type": "line"})
                last = len(trend["periods"])
                chart.add_series({"name": f"Sum of {metric}", "categories": ["Monthly trend", 1, 0, last, 0], "values": ["Monthly trend", 1, 1, last, 1]})
                ws.insert_chart(1, 4, chart)
            ws.write_string(len(trend["periods"]) + 3, 0, "Missing calendar months are not filled; growth is undefined after zero.")

        insight_sheet = book.add_worksheet("Computed insights")
        insight_sheet.write_row(0, 0, ["Observation type", "Evidence", "Method", "Source rows", "Used rows", "Limitations", "Next question"], head)
        for row, item in enumerate(findings, start=1):
            for col, value in enumerate([item["kind"], str(item["evidence"]), item["method"], item["scope"]["source_rows"], item["scope"]["used_rows"], "; ".join(item["limitations"]), item["next_question"]]):
                safe(insight_sheet, row, col, value)
        insight_sheet.set_column(0, 0, 24)
        insight_sheet.set_column(1, 2, 55)
        insight_sheet.set_column(5, 6, 65)

        if include_data:
            data = book.add_worksheet("Parsed data")
            for col, name in enumerate(frame.columns):
                data.write_string(0, col, name, head)
            for row, record in enumerate(frame.itertuples(index=False, name=None), start=1):
                for col, value in enumerate(record):
                    safe(data, row, col, value)
            data.freeze_panes(1, 0)
            data.autofilter(0, 0, len(frame), len(frame.columns) - 1)
    finally:
        book.close()
    output.seek(0)
    return output
