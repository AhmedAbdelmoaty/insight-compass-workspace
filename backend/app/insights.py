"""Conservative, deterministic findings from uploaded data."""

from __future__ import annotations

import math

import pandas as pd


def discover(frame: pd.DataFrame, *, metric: str | None = None, group_by: str | None = None, date_column: str | None = None) -> list[dict]:
    if metric is not None and (metric not in frame or not pd.api.types.is_numeric_dtype(frame[metric])):
        raise ValueError("Select a numeric metric")
    if group_by is not None and group_by not in frame:
        raise ValueError("Group column not found")
    if date_column is not None and (date_column not in frame or not pd.api.types.is_datetime64_any_dtype(frame[date_column])):
        raise ValueError("Select a parsed date column")
    total_rows = len(frame)
    findings: list[dict] = []

    def add(kind: str, score: float, evidence: dict, method: str, used_rows: int, limitations: list[str], next_question: str) -> None:
        findings.append({"kind": kind, "score": round(score, 4), "evidence": evidence, "method": method, "scope": {"source_rows": total_rows, "used_rows": used_rows}, "limitations": limitations, "next_question": next_question, "classification": "observation"})

    if total_rows:
        missing = frame.isna().sum().sort_values(ascending=False)
        if len(missing) and missing.iloc[0]:
            column, count = str(missing.index[0]), int(missing.iloc[0])
            add("missing_values", min(0.9, count / total_rows), {"column": column, "count": count, "percent": round(count / total_rows * 100, 4)}, "blank cells divided by source rows", total_rows, ["Missingness may not be random; its cause is unknown."], "Are missing values concentrated in a particular segment or period?")
        duplicates = int(frame.duplicated().sum())
        if duplicates:
            add("duplicate_rows", min(0.8, duplicates / total_rows), {"count": duplicates, "percent": round(duplicates / total_rows * 100, 4)}, "exact duplicate rows after parsing", total_rows, ["Identical rows may be legitimate repeated events."], "Do repeated rows represent distinct events or import duplication?")

    if metric is not None and group_by is not None and metric != group_by:
        complete = frame[[group_by, metric]].dropna()
        if len(complete) >= 4:
            grouped = complete.groupby(group_by, sort=False)[metric].agg(["sum", "count"])
            if 2 <= len(grouped) <= 50:
                values = grouped["sum"].sort_values(ascending=False)
                top, bottom = values.index[0], values.index[-1]
                high, low = float(values.iloc[0]), float(values.iloc[-1])
                if math.isfinite(high) and math.isfinite(low):
                    add("segment_difference", min(0.85, len(complete) / max(total_rows, 1) * 0.7), {"metric": metric, "group_by": group_by, "highest_group": str(top), "highest_sum": high, "lowest_group": str(bottom), "lowest_sum": low, "difference": high - low}, "sum by nonmissing group and metric; highest minus lowest", len(complete), ["Group sizes may differ; totals alone do not establish performance or causation.", "Units and business meaning require confirmation."], "Do group sizes or definitions explain the difference?")
                    grand_total = float(values.sum())
                    if grand_total > 0 and (values >= 0).all() and high / grand_total >= 0.5:
                        add("concentration", min(0.9, high / grand_total), {"metric": metric, "group_by": group_by, "group": str(top), "sum": high, "total": grand_total, "share_percent": round(high / grand_total * 100, 4)}, "largest nonnegative group sum divided by all group sums", len(complete), ["A high share describes concentration, not necessarily risk."], "Would the total change materially if this group declined?")

    if metric is not None and date_column is not None:
        complete = frame[[date_column, metric]].dropna()
        if len(complete) >= 4:
            monthly = complete.groupby(complete[date_column].dt.to_period("M"))[metric].sum().sort_index()
            if len(monthly) >= 2:
                before, current = float(monthly.iloc[-2]), float(monthly.iloc[-1])
                if math.isfinite(before) and math.isfinite(current):
                    percent = None if before == 0 else round((current / before - 1) * 100, 4)
                    add("period_change", min(0.8, len(complete) / max(total_rows, 1) * 0.6), {"metric": metric, "previous_period": str(monthly.index[-2]), "current_period": str(monthly.index[-1]), "previous_sum": before, "current_sum": current, "difference": current - before, "growth_percent": percent}, "sum by populated calendar month; current minus previous populated month", len(complete), ["Missing calendar months are not filled; the last two populated months may not be adjacent.", "Growth percent is undefined when the previous value is zero."], "Are these periods comparable in duration, coverage, and seasonality?")
    findings.sort(key=lambda item: (-item["score"], item["kind"]))
    return findings[:10]
