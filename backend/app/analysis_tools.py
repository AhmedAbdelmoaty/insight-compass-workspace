"""Bounded, deterministic analytical tools. Uploaded values are data, never code."""

from __future__ import annotations

import math
import numbers
from typing import Any, Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ToolError(ValueError):
    pass


class StrictArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Filter(StrictArgs):
    column: str
    operator: Literal["eq", "ne", "gt", "ge", "lt", "le", "contains", "is_missing", "not_missing"]
    value: str | float | int | None = None


class FilterArgs(StrictArgs):
    filters: list[Filter] = Field(default_factory=list, max_length=5)


class ColumnArgs(FilterArgs):
    column: str


class GroupArgs(FilterArgs):
    group_by: str
    metric: str | None = None
    operation: Literal["count", "sum", "mean", "median", "min", "max"] = "count"


class TrendArgs(FilterArgs):
    date_column: str
    metric: str | None = None
    operation: Literal["count", "sum", "mean"] = "count"
    period: Literal["month", "quarter", "year"] = "month"


class PairArgs(FilterArgs):
    first: str
    second: str


class OutlierArgs(FilterArgs):
    column: str
    multiplier: float = Field(default=1.5, gt=0, le=10)


class DistributionArgs(FilterArgs):
    column: str
    bins: int = Field(default=8, ge=2, le=20)


class CleanArgs(FilterArgs):
    drop_duplicates: bool = False
    drop_missing_in: list[str] = Field(default_factory=list, max_length=20)


def clean_frame(frame: pd.DataFrame, args: CleanArgs) -> pd.DataFrame:
    """Apply only user-selected row removals; never mutate the uploaded frame."""
    data = _filter(frame, args.filters)
    for name in args.drop_missing_in:
        _column(data, name)
    if args.drop_duplicates:
        data = data.drop_duplicates()
    if args.drop_missing_in:
        data = data.dropna(subset=args.drop_missing_in)
    return data.copy()


SCHEMAS: dict[str, type[StrictArgs]] = {
    "inspect_dataset": StrictArgs,
    "check_data_quality": StrictArgs,
    "describe_column": ColumnArgs,
    "filter_data": FilterArgs,
    "group_and_aggregate": GroupArgs,
    "calculate_kpis": ColumnArgs,
    "analyze_trends": TrendArgs,
    "compare_segments": GroupArgs,
    "analyze_variance": PairArgs,
    "analyze_contribution": GroupArgs,
    "analyze_correlation": PairArgs,
    "detect_outliers": OutlierArgs,
    "analyze_distribution": DistributionArgs,
    "discover_insights": StrictArgs,
    "clean_dataset": CleanArgs,
}


def _column(frame: pd.DataFrame, name: str, *, numeric: bool = False) -> pd.Series:
    if name not in frame.columns:
        raise ToolError(f"Column not found: {name}")
    result = frame[name]
    if numeric and not pd.api.types.is_numeric_dtype(result):
        raise ToolError(f"Numeric column required: {name}")
    return result


def _finite(value: Any) -> float | int | str | None:
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, numbers.Real):
        if not math.isfinite(float(value)):
            raise ToolError("Calculation is outside the supported numerical range")
        return float(value)
    return str(value)


def _filter(frame: pd.DataFrame, filters: list[Filter]) -> pd.DataFrame:
    for item in filters:
        series = _column(frame, item.column)
        if item.operator in {"is_missing", "not_missing"}:
            mask = series.isna()
            if item.operator == "not_missing":
                mask = ~mask
        elif item.operator == "contains":
            if item.value is None:
                raise ToolError("Filter value is required")
            mask = series.astype("string").str.contains(str(item.value), regex=False, case=False, na=False)
        elif item.operator in {"gt", "ge", "lt", "le"}:
            if item.value is None:
                raise ToolError("Filter value is required")
            try:
                target = float(item.value) if pd.api.types.is_numeric_dtype(series) else pd.Timestamp(item.value)
            except (TypeError, ValueError) as exc:
                raise ToolError("Filter value has the wrong type") from exc
            if not (pd.api.types.is_numeric_dtype(series) or pd.api.types.is_datetime64_any_dtype(series)):
                raise ToolError("Ordered filters require a number or date column")
            mask = {"gt": series.gt, "ge": series.ge, "lt": series.lt, "le": series.le}[item.operator](target)
        else:
            if item.value is None:
                raise ToolError("Filter value is required")
            if pd.api.types.is_numeric_dtype(series):
                try:
                    target = float(item.value)
                except (TypeError, ValueError) as exc:
                    raise ToolError("Filter value has the wrong type") from exc
            else:
                target = str(item.value)
            mask = series.eq(target) if item.operator == "eq" else series.ne(target)
        frame = frame.loc[mask.fillna(False)]
    return frame


def run_tool(frame: pd.DataFrame, tool: str, parameters: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate parameters and return facts with explicit row provenance."""
    if tool not in SCHEMAS:
        raise ToolError("Unknown analytical tool")
    try:
        args = SCHEMAS[tool].model_validate(parameters or {})
    except ValidationError as exc:
        raise ToolError(str(exc)) from exc
    source_rows = len(frame)
    filters = getattr(args, "filters", [])
    data = _filter(frame, filters)
    rows = len(data)
    limitations: list[str] = []
    if rows == 0:
        limitations.append("No rows matched; no numerical conclusion is available.")
    result: dict[str, Any]
    if tool == "inspect_dataset":
        result = {"columns": [{"name": c, "type": str(data[c].dtype)} for c in data], "rows": rows}
    elif tool == "check_data_quality":
        categories = {}
        invalid_numeric = {}
        for column in data:
            series = data[column]
            if not pd.api.types.is_object_dtype(series):
                continue
            values = series.dropna().astype(str)
            parsed = pd.to_numeric(values, errors="coerce")
            if 0 < parsed.notna().sum() < len(values):
                invalid_numeric[column] = int(parsed.isna().sum())
            if values.nunique() > 30:
                continue
            variants = values.groupby(values.str.strip().str.casefold()).nunique()
            inconsistent = int((variants > 1).sum())
            if inconsistent:
                categories[column] = inconsistent
        result = {"missing_by_column": {c: int(data[c].isna().sum()) for c in data}, "duplicate_rows": int(data.duplicated().sum()), "inconsistent_category_groups": categories, "invalid_numeric_by_column": invalid_numeric}
    elif tool in {"describe_column", "calculate_kpis"}:
        series = _column(data, args.column)
        result = {"column": args.column, "non_missing": int(series.count()), "missing": int(series.isna().sum()), "distinct": int(series.nunique(dropna=True))}
        if pd.api.types.is_numeric_dtype(series) and series.count():
            result.update({"sum": _finite(series.sum()), "mean": _finite(series.mean()), "median": _finite(series.median()), "min": _finite(series.min()), "max": _finite(series.max()), "std_sample": _finite(series.std()) if series.count() > 1 else None})
            if series.count() < 2:
                limitations.append("Sample standard deviation requires at least two values.")
    elif tool == "filter_data":
        result = {"matched_rows": rows}
    elif tool in {"group_and_aggregate", "compare_segments", "analyze_contribution"}:
        group = _column(data, args.group_by)
        if args.operation != "count":
            if args.metric is None or args.metric == args.group_by:
                raise ToolError("Choose a numeric metric distinct from the group column")
            _column(data, args.metric, numeric=True)
        if tool == "analyze_contribution" and args.operation != "sum":
            raise ToolError("Contribution requires a sum operation")
        grouped = data.groupby(group, dropna=False, sort=False)
        values = grouped.size() if args.operation == "count" else getattr(grouped[args.metric], args.operation)()
        values = values.dropna().sort_values(ascending=False)
        if len(values) > 100:
            limitations.append("Only the top 100 groups are returned.")
        total = float(values.sum()) if tool == "analyze_contribution" else None
        if tool == "analyze_contribution" and (not math.isfinite(total) or total <= 0 or (values < 0).any()):
            raise ToolError("Contribution requires a positive total and nonnegative group values")
        result_rows = []
        for key, value in values.head(100).items():
            entry = {"group": "(missing)" if pd.isna(key) else str(key), "value": _finite(value)}
            if total is not None:
                entry["share_percent"] = _finite(float(value) / total * 100)
            result_rows.append(entry)
        result = {"groups": result_rows, "total_groups": len(values), "metric": args.metric, "operation": args.operation, "used_rows": int(data[args.metric].notna().sum()) if args.operation != "count" else rows}
        if tool == "compare_segments" and len(values) >= 2:
            result["top_minus_second"] = _finite(float(values.iloc[0]) - float(values.iloc[1]))
    elif tool == "analyze_trends":
        dates = _column(data, args.date_column)
        if not pd.api.types.is_datetime64_any_dtype(dates):
            raise ToolError("A parsed date column is required")
        if args.operation != "count":
            if args.metric is None:
                raise ToolError("Choose a numeric metric")
            _column(data, args.metric, numeric=True)
        freq = {"month": "M", "quarter": "Q", "year": "Y"}[args.period]
        valid = data.loc[dates.notna()].copy()
        valid["__period__"] = dates.loc[dates.notna()].dt.to_period(freq)
        grouped = valid.groupby("__period__", sort=True)
        values = grouped.size() if args.operation == "count" else getattr(grouped[args.metric], args.operation)()
        periods = []
        previous = None
        for period, value in values.items():
            growth = None if previous is None or previous == 0 or pd.isna(value) else _finite((float(value) / float(previous) - 1) * 100)
            periods.append({"period": str(period), "value": _finite(value), "growth_percent": growth})
            previous = value
        if len(values) > 120:
            limitations.append("Only the latest 120 populated periods are returned; missing periods are not filled.")
        result = {"periods": periods[-120:], "period": args.period, "operation": args.operation, "used_rows": len(valid)}
    elif tool in {"analyze_variance", "analyze_correlation"}:
        _column(data, args.first, numeric=True)
        _column(data, args.second, numeric=True)
        if args.first == args.second:
            raise ToolError("Choose two distinct columns")
        paired = data[[args.first, args.second]].dropna()
        if tool == "analyze_variance":
            delta = paired[args.first] - paired[args.second]
            result = {"paired_rows": len(paired), "total_difference": _finite(delta.sum()) if len(delta) else None, "mean_difference": _finite(delta.mean()) if len(delta) else None, "method": "first minus second on complete pairs"}
        else:
            correlation = paired[args.first].corr(paired[args.second]) if len(paired) >= 3 else None
            result = {"paired_rows": len(paired), "pearson_r": _finite(correlation) if correlation is not None else None,
                      "first": args.first, "second": args.second,
                      "points": [{"x": _finite(x), "y": _finite(y)} for x, y in paired.iloc[:200].itertuples(index=False, name=None)]}
            if len(paired) > 200:
                limitations.append("Scatter display contains only the first 200 complete pairs.")
            limitations.append("Correlation does not establish causation.")
            if len(paired) < 3:
                limitations.append("At least three complete pairs are required.")
    elif tool == "detect_outliers":
        values = _column(data, args.column, numeric=True).dropna()
        if len(values) < 4:
            result = {"outlier_count": None, "method": "Tukey IQR"}
            limitations.append("At least four numeric values are required.")
        else:
            low, high = values.quantile([0.25, 0.75])
            iqr = high - low
            lower, upper = low - args.multiplier * iqr, high + args.multiplier * iqr
            inliers = values[(values >= lower) & (values <= upper)]
            result = {"outlier_count": int(((values < lower) | (values > upper)).sum()), "lower_bound": _finite(lower), "upper_bound": _finite(upper), "q1": _finite(low), "median": _finite(values.median()), "q3": _finite(high), "min": _finite(values.min()), "max": _finite(values.max()), "whisker_low": _finite(inliers.min()), "whisker_high": _finite(inliers.max()), "method": "Tukey IQR"}
            if iqr == 0:
                limitations.append("IQR is zero; this rule flags all values differing from the quartiles.")
    elif tool == "analyze_distribution":
        values = _column(data, args.column, numeric=True).dropna()
        if values.empty:
            result = {"bins": [], "used_rows": 0, "method": "equal-width numeric histogram"}
        elif values.min() == values.max():
            result = {"bins": [{"lower": _finite(values.iloc[0]), "upper": _finite(values.iloc[0]), "count": len(values)}], "used_rows": len(values), "method": "single-value distribution"}
        else:
            counts, edges = np.histogram(values.to_numpy(dtype=float), bins=args.bins)
            result = {"bins": [{"lower": _finite(edges[i]), "upper": _finite(edges[i + 1]), "count": int(count)} for i, count in enumerate(counts)], "used_rows": len(values), "method": "equal-width numeric histogram; each value belongs to one bin"}
    elif tool == "discover_insights":
        facts = []
        for name in data.columns[:20]:
            missing = int(data[name].isna().sum())
            if rows and missing:
                facts.append({"kind": "missing", "column": name, "count": missing, "percent": _finite(100 * missing / rows)})
        duplicates = int(data.duplicated().sum())
        if duplicates:
            facts.append({"kind": "duplicates", "count": duplicates})
        result = {"findings": facts[:10], "method": "deterministic quality rules; no business interpretation"}
    else:  # clean_dataset: preview only; originals are immutable.
        before = len(data)
        data = clean_frame(frame, args)
        result = {"rows_before": before, "rows_after": len(data), "removed_rows": before - len(data), "preview_only": True}
    return {"tool": tool, "result": result, "provenance": {"source_rows": source_rows, "filtered_rows": rows, "filters": [f.model_dump() for f in filters], "missing_treatment": "Excluded only where the calculation requires a value", "unit": "Unspecified; confirm source metadata", "limitations": limitations}}
