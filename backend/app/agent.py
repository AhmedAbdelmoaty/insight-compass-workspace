"""Bounded local analytical workflow; no model is connected or simulated."""

from __future__ import annotations

from typing import Annotated, Any, Literal

import pandas as pd
from pydantic import BaseModel, Field

from backend.app.analysis_tools import ToolError, run_tool
from backend.app.knowledge import retrieve

CLARIFICATION_CODES = {
    "Which numeric column represents the metric, and what are its units and business definition?": "metric_definition",
    "Which parsed date column and period should define the trend?": "date_definition",
    "Which aggregation (count, sum, or mean) is meaningful by calendar month, and are periods comparable?": "trend_aggregation",
    "Which category column defines the groups to compare?": "group_definition",
    "Which aggregation (count, sum, or mean) is appropriate for these groups? Group sizes may differ.": "group_aggregation",
}


class Step(BaseModel):
    tool: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class WorkflowRequest(BaseModel):
    sheet: str | None = None
    question: str = Field(min_length=3, max_length=1000)
    mode: Literal["analyst", "thinking"] = "analyst"
    steps: list[Step] = Field(default_factory=list, max_length=4)
    metric: str | None = None
    group_by: str | None = None
    date_column: str | None = None
    aggregation: Literal["count", "sum", "mean"] | None = None
    business_context: str | None = Field(default=None, max_length=500)
    previous_questions: list[Annotated[str, Field(max_length=200)]] = Field(default_factory=list, max_length=3)


def _automatic_plan(frame: pd.DataFrame, request: WorkflowRequest) -> tuple[list[Step], list[str]]:
    """Choose only explicit, validated columns; ask rather than guess business definitions."""
    steps = [Step(tool="inspect_dataset"), Step(tool="check_data_quality")]
    clarify: list[str] = []
    question = request.question.lower()
    if request.metric is None:
        clarify.append("Which numeric column represents the metric, and what are its units and business definition?")
        return steps, clarify
    if request.metric not in frame or not pd.api.types.is_numeric_dtype(frame[request.metric]):
        raise ToolError("Choose a numeric metric column present in this dataset")
    if any(word in question for word in ("trend", "time", "month", "period", "اتجاه", "زمن", "شهر", "فترة")):
        if request.date_column is None:
            clarify.append("Which parsed date column and period should define the trend?")
        elif request.aggregation is None:
            clarify.append("Which aggregation (count, sum, or mean) is meaningful by calendar month, and are periods comparable?")
        else:
            steps.append(Step(tool="analyze_trends", parameters={"date_column": request.date_column, "metric": request.metric, "operation": request.aggregation, "period": "month"}))
    elif any(word in question for word in ("group", "segment", "compare", "category", "مجموع", "شريح", "مقارن", "فئة")):
        if request.group_by is None:
            clarify.append("Which category column defines the groups to compare?")
        elif request.aggregation is None:
            clarify.append("Which aggregation (count, sum, or mean) is appropriate for these groups? Group sizes may differ.")
        else:
            steps.append(Step(tool="group_and_aggregate", parameters={"group_by": request.group_by, "metric": request.metric, "operation": request.aggregation}))
    elif any(word in question for word in ("outlier", "anomal", "شاذ", "استثن")):
        steps.append(Step(tool="detect_outliers", parameters={"column": request.metric}))
    elif any(word in question for word in ("distribution", "histogram", "توزيع")):
        steps.append(Step(tool="analyze_distribution", parameters={"column": request.metric}))
    else:
        steps.append(Step(tool="describe_column", parameters={"column": request.metric}))
    return steps, clarify


def _story(evidence: list[dict], question: str, clarification: list[str]) -> dict:
    findings = []
    charts = []
    for item in evidence:
        tool, result = item["tool"], item["result"]
        if tool in {"describe_column", "calculate_kpis"}:
            findings.append({"kind": "numeric_summary", "evidence_id": item["evidence_id"], "values": {key: result.get(key) for key in ("column", "non_missing", "missing", "sum", "mean", "median")}, "classification": "computed_fact"})
        elif tool == "group_and_aggregate":
            findings.append({"kind": "group_comparison", "evidence_id": item["evidence_id"], "values": {"groups": result.get("groups", [])[:10], "operation": result["operation"], "metric": result["metric"]}, "classification": "computed_fact"})
            charts.append({"type": "bar", "evidence_id": item["evidence_id"], "category": "group", "value": "value", "limit": 10})
        elif tool == "analyze_trends":
            findings.append({"kind": "time_trend", "evidence_id": item["evidence_id"], "values": {"periods": result["periods"][-12:], "operation": result["operation"]}, "classification": "computed_fact"})
            charts.append({"type": "line", "evidence_id": item["evidence_id"], "category": "period", "value": "value", "limit": 12})
        elif tool == "detect_outliers":
            findings.append({"kind": "outlier_flags", "evidence_id": item["evidence_id"], "values": {"outlier_count": result["outlier_count"], "method": result["method"]}, "classification": "computed_fact"})
    limits = list(dict.fromkeys(limit for item in evidence for limit in item["provenance"]["limitations"]))
    return {"question": question, "executive_summary": None, "findings": findings, "chart_specs": charts, "business_implications": [], "hypotheses": [], "recommendations": [], "limitations": limits, "clarification_questions": clarification, "interpretation_status": "deterministic_evidence_only"}


def execute_workflow(frame: pd.DataFrame, request: WorkflowRequest) -> dict:
    steps, clarification = (request.steps, []) if request.steps else _automatic_plan(frame, request)
    knowledge = retrieve(" ".join([request.question, request.business_context or "", *request.previous_questions]), tools=[step.tool for step in steps], columns=list(frame.columns))
    evidence = []
    for index, step in enumerate(steps):
        fact = run_tool(frame, step.tool, step.parameters)
        fact["evidence_id"] = f"step-{index + 1}"
        evidence.append(fact)
    prompts = ["What decision will this analysis inform?", "Which metric definition and time window should be used?"] if request.mode == "thinking" else []
    prompts.extend(clarification)
    return {
        "mode": request.mode,
        "provider_state": "unconfigured",
        "plan": [{"step": index + 1, "tool": step.tool, "parameters": step.parameters} for index, step in enumerate(steps)],
        "knowledge": knowledge,
        "evidence": evidence,
        "thinking_prompts": prompts,
        "interpretation": None,
        "story": _story(evidence, request.question, clarification),
        "clarification_questions": clarification,
        "clarification_codes": [CLARIFICATION_CODES.get(question, "other") for question in clarification],
        "limitations": ["No AI provider is connected; results are deterministic tool output only."] + (["No analytical steps were requested."] if not evidence else []),
    }
