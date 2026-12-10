"""Schema-grounded Power BI suggestions; no PBIX or semantic-model access."""

from __future__ import annotations

import re

import pandas as pd


def advise(frame: pd.DataFrame, metric: str | None = None) -> dict:
    if metric is not None and (metric not in frame or not pd.api.types.is_numeric_dtype(frame[metric])):
        raise ValueError("Choose a numeric column for a measure template")
    numeric = [name for name in frame if pd.api.types.is_numeric_dtype(frame[name])]
    dates = [name for name in frame if pd.api.types.is_datetime64_any_dtype(frame[name])]
    dimensions = [name for name in frame if name not in numeric + dates and 1 < frame[name].nunique(dropna=True) <= min(50, max(len(frame) // 2, 2))]
    missing = {name: int(frame[name].isna().sum()) for name in frame if frame[name].isna().any()}
    formulas = [{"name": "Row count", "dax": "Row count = COUNTROWS('FactData')", "status": "template_not_executed"}]
    if metric and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_ ]{0,60}", metric):
        formulas.extend([
            {"name": f"Total {metric}", "dax": f"Total {metric} = SUM('FactData'[{metric}])", "status": "template_not_executed"},
            {"name": f"Average {metric}", "dax": f"Average {metric} = AVERAGE('FactData'[{metric}])", "status": "template_not_executed"},
        ])
    return {
        "source_rows": len(frame),
        "suggested_fact_table": "FactData",
        "grain": "Unknown: confirm what one source row represents before modeling.",
        "numeric_candidates": numeric[:30],
        "dimension_candidates": dimensions[:20],
        "date_candidates": dates[:20],
        "measures": formulas,
        "power_query_checks": [{"column": name, "missing_count": count, "action": "Inspect missingness before choosing removal or replacement."} for name, count in list(missing.items())[:20]],
        "model_guidance": [
            "Treat this single uploaded table as a staging source; confirm event grain and keys before separating facts and dimensions.",
            "Create relationships only after identifying validated unique keys on dimension tables; cardinality cannot be established from this one table alone.",
            "Prefer explicit measures for reusable summaries; verify filter context and never sum rates without a defined numerator and denominator.",
            "Minimize bidirectional filtering unless a specific modeling requirement justifies it.",
        ],
        "date_guidance": "For classic DAX time intelligence, create and mark a complete date table with unique, nonblank, contiguous dates spanning full years." if dates else "No parsed date column was found; time intelligence requires a suitable date field and date table.",
        "report_pages": ["Overview with approved KPI definitions and units", "Segment comparison using validated dimensions"] + (["Time trend with a verified date table"] if dates else []),
        "limitations": ["DAX expressions are templates for a table named FactData. They were not executed in Power BI.", "The tool has not inspected a Power BI model, relationships, report, PBIX, PBIP, or PBIR file.", "Numeric columns are only candidates; additive business meaning must be confirmed."],
        "sources": [
            "https://learn.microsoft.com/en-us/power-bi/guidance/star-schema",
            "https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-date-tables",
            "https://learn.microsoft.com/en-us/power-bi/guidance/relationships-bidirectional-filtering",
            "https://learn.microsoft.com/en-us/dax/calculate-function-dax/",
        ],
    }
