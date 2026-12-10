"""Bounded analytical workflow; deterministic tools remain authoritative."""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal

import pandas as pd
from pydantic import BaseModel, Field

from backend.app.ai_provider import (
    AnalysisProvider,
    InvalidProviderResponse,
    ProviderRequest,
    ProviderUnavailable,
    ToolProposal,
    build_private_context,
    complete_with_provider,
)
from backend.app.analysis_tools import ToolError, run_tool
from backend.app.fields import field_role
from backend.app.gemini_provider import GENERATION_SECONDS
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
    language: Literal["en", "ar"] = "en"
    steps: list[Step] = Field(default_factory=list, max_length=4)
    metric: str | None = None
    group_by: str | None = None
    date_column: str | None = None
    aggregation: Literal["count", "sum", "mean"] | None = None
    business_context: str | None = Field(default=None, max_length=500)
    previous_questions: list[Annotated[str, Field(max_length=200)]] = Field(default_factory=list, max_length=3)
    consent_external_ai: bool = False
    share_column_names: bool = False


def _automatic_plan(frame: pd.DataFrame, request: WorkflowRequest) -> tuple[list[Step], list[str], list[str]]:
    """Use unambiguous schema clues; state every inferred calculation assumption."""
    def say(en: str, ar: str) -> str:
        return ar if request.language == "ar" else en

    steps = [Step(tool="inspect_dataset"), Step(tool="check_data_quality")]
    clarify: list[str] = []
    assumptions: list[str] = []
    question = " ".join([*request.previous_questions, request.question]).lower()
    numeric = [name for name in frame if field_role(name, frame[name]) == "measure"]
    dates = [name for name in frame if pd.api.types.is_datetime64_any_dtype(frame[name])]
    categories = [name for name in frame if field_role(name, frame[name]) == "dimension" and 1 < frame[name].nunique(dropna=True) <= 20]
    if len(numeric) == 2 and any(word in question for word in ("correlat", "relationship", "scatter", "ارتباط", "علاقه", "علاقة")):
        steps.append(Step(tool="analyze_correlation", parameters={"first": numeric[0], "second": numeric[1]}))
        assumptions.append(say("Used the two numeric fields as a provisional relationship; correlation does not establish causation.", "استخدمت الحقلين الرقميين لفحص علاقة مبدئية؛ الارتباط لا يثبت السببية."))
        return steps, clarify, assumptions
    metric = request.metric or next((name for name in numeric if name.lower() in question), None)
    if metric is None and len(numeric) == 1:
        metric = numeric[0]
        assumptions.append(say(f"Used the sole numeric field '{metric}' as a provisional metric; confirm its business meaning and units.", f"استخدمت الحقل الرقمي الوحيد '{metric}' كمقياس مبدئي؛ تحقق من معناه التجاري ووحدته."))
    if metric is None:
        steps.append(Step(tool="discover_insights"))
        if numeric:
            clarify.append(say("Which numeric column represents the metric, and what are its units and business definition?", "أي عمود رقمي يمثل المقياس، وما وحدته وتعريفه التجاري؟"))
        return steps, clarify, assumptions
    if metric not in frame or not pd.api.types.is_numeric_dtype(frame[metric]):
        raise ToolError("Choose a numeric metric column present in this dataset")
    group = request.group_by or next((name for name in categories if name.lower() in question), None)
    date = request.date_column or (dates[0] if len(dates) == 1 else None)
    if group is None and len(categories) == 1:
        group = categories[0]
    inferred_operation = "mean" if any(word in metric.lower() for word in ("rate", "ratio", "percent", "price", "score", "average")) else "sum" if any(word in metric.lower() for word in ("amount", "revenue", "sales", "cost", "profit", "quantity", "units")) else None
    if any(word in question for word in ("dashboard", "لوحة", "ملخص مرئي")) and group and date and (request.aggregation or inferred_operation):
        operation = request.aggregation or inferred_operation
        steps.append(Step(tool="group_and_aggregate", parameters={"group_by": group, "metric": metric, "operation": operation}))
        steps.append(Step(tool="analyze_trends", parameters={"date_column": date, "metric": metric, "operation": operation, "period": "month"}))
        assumptions.append(say(f"Used {operation} by '{group}' and by month for a provisional dashboard; confirm metric meaning and comparable periods.", f"استخدمت ({operation}) حسب '{group}' وبحسب الشهر للوحة مبدئية؛ تحقق من معنى المقياس وقابلية مقارنة الفترات."))
    elif any(word in question for word in ("trend", "time", "month", "period", "اتجاه", "زمن", "شهر", "فترة")):
        if date is None:
            clarify.append(say("Which parsed date column and period should define the trend?", "أي عمود تاريخ وفترة زمنية يجب استخدامهما للاتجاه؟"))
        elif request.aggregation is None and inferred_operation is None:
            clarify.append(say("Which aggregation (count, sum, or mean) is meaningful by calendar month, and are periods comparable?", "هل التجميع الشهري المناسب هو العدد أم المجموع أم المتوسط، وهل الفترات قابلة للمقارنة؟"))
        else:
            operation = request.aggregation or inferred_operation
            steps.append(Step(tool="analyze_trends", parameters={"date_column": date, "metric": metric, "operation": operation, "period": "month"}))
            if request.aggregation is None:
                assumptions.append(say(f"Used monthly {operation} for '{metric}' based on its field name; verify this aggregation and period comparability.", f"استخدمت تجميعًا شهريًا ({operation}) للحقل '{metric}' استنادًا إلى اسمه؛ تحقق من ملاءمة التجميع وقابلية مقارنة الفترات."))
    elif any(word in question for word in ("group", "segment", "compare", "category", "مجموع", "شريح", "مقارن", "فئة")):
        if group is None:
            clarify.append(say("Which category column defines the groups to compare?", "أي عمود تصنيفي يحدد المجموعات المطلوب مقارنتها؟"))
        else:
            operation = request.aggregation or inferred_operation or "count"
            steps.append(Step(tool="group_and_aggregate", parameters={"group_by": group, "metric": metric if operation != "count" else None, "operation": operation}))
            if request.aggregation is None:
                assumptions.append(say(f"Used {operation} by '{group}' as a provisional comparison; group sizes and units may differ.", f"استخدمت ({operation}) حسب '{group}' للمقارنة المبدئية؛ قد تختلف أحجام المجموعات والوحدات."))
    elif any(word in question for word in ("outlier", "anomal", "شاذ", "استثن")):
        steps.append(Step(tool="detect_outliers", parameters={"column": metric}))
    elif any(word in question for word in ("distribution", "histogram", "توزيع")):
        steps.append(Step(tool="analyze_distribution", parameters={"column": metric}))
    else:
        steps.append(Step(tool="describe_column", parameters={"column": metric}))
        if group and len(steps) < 4:
            operation = request.aggregation or inferred_operation or "count"
            steps.append(Step(tool="group_and_aggregate", parameters={"group_by": group, "metric": metric if operation != "count" else None, "operation": operation}))
            assumptions.append(say(f"Used {operation} by '{group}' as a provisional overview; confirm metric meaning, units, and group comparability.", f"استخدمت ({operation}) حسب '{group}' للعرض المبدئي؛ تحقق من معنى المقياس ووحدته وقابلية مقارنة المجموعات."))
        elif len(steps) < 4:
            steps.append(Step(tool="detect_outliers", parameters={"column": metric}))
    return steps, clarify, assumptions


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
            if result.get("q1") is not None:
                charts.append({"type": "box", "evidence_id": item["evidence_id"], "method": result["method"]})
        elif tool == "analyze_distribution":
            charts.append({"type": "histogram", "evidence_id": item["evidence_id"], "bins": len(result["bins"])})
        elif tool == "analyze_correlation":
            if result.get("points"):
                charts.append({"type": "scatter", "evidence_id": item["evidence_id"], "limit": len(result["points"])})
    limits = list(dict.fromkeys(limit for item in evidence for limit in item["provenance"]["limitations"]))
    return {"question": question, "executive_summary": None, "findings": findings, "chart_specs": charts, "business_implications": [], "hypotheses": [], "recommendations": [], "limitations": limits, "clarification_questions": clarification, "interpretation_status": "deterministic_evidence_only"}


def execute_workflow(frame: pd.DataFrame, request: WorkflowRequest, *, inspect_only: bool = False) -> dict:
    steps, clarification, assumptions = (request.steps, [], []) if request.steps else (
        ([Step(tool="inspect_dataset"), Step(tool="check_data_quality")], [], [])
        if inspect_only else _automatic_plan(frame, request)
    )
    if not inspect_only and not request.steps and any(word in request.question.lower() for word in ("dashboard", "لوحة")):
        metric = next((step.parameters.get("metric") for step in steps if step.tool == "group_and_aggregate" and step.parameters.get("metric")), None)
        if metric:
            steps = [*steps, Step(tool="calculate_kpis", parameters={"column": metric})]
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
        "story": {**_story(evidence, request.question, clarification), "assumptions": assumptions},
        "clarification_questions": clarification,
        "clarification_codes": [CLARIFICATION_CODES.get(question, "other") for question in clarification],
        "assumptions": assumptions,
        "limitations": ["No AI provider is connected; results are deterministic tool output only."] + (["No analytical steps were requested."] if not evidence else []),
    }


def _proposed_step(proposal: ToolProposal, aliases: dict[str, str], frame: pd.DataFrame) -> Step | None:
    if proposal.tool == "none":
        return None

    def field(alias: str | None, *, measure: bool = False) -> str:
        if alias not in aliases:
            raise ToolError("AI requested an unavailable field")
        name = aliases[alias]
        if measure and field_role(name, frame[name]) != "measure":
            raise ToolError("Choose a measure for this numerical calculation")
        return name

    first = proposal.first_field
    if proposal.tool in {"describe_column", "calculate_kpis", "detect_outliers", "analyze_distribution"}:
        return Step(tool=proposal.tool, parameters={"column": field(first, measure=True)})
    if proposal.tool in {"analyze_correlation", "analyze_variance"}:
        return Step(tool=proposal.tool, parameters={"first": field(first, measure=True), "second": field(proposal.second_field, measure=True)})
    if proposal.tool == "group_and_aggregate":
        if proposal.operation is None:
            raise ToolError("AI omitted the aggregation method")
        return Step(tool=proposal.tool, parameters={"group_by": field(proposal.group_field), "metric": field(first, measure=True) if proposal.operation != "count" else None, "operation": proposal.operation})
    if proposal.tool == "analyze_trends":
        if proposal.operation is None:
            raise ToolError("AI omitted the aggregation method")
        return Step(tool=proposal.tool, parameters={"date_column": field(proposal.date_field), "metric": field(first, measure=True) if proposal.operation != "count" else None, "operation": proposal.operation, "period": proposal.period})
    return Step(tool="discover_insights")


async def execute_ai_workflow(frame: pd.DataFrame, request: WorkflowRequest, provider: AnalysisProvider | None, model: str | None) -> dict:
    """Let the model answer directly or select one validated calculation."""
    if not request.consent_external_ai or provider is None or not model:
        output = execute_workflow(frame, request)
        return {**output, "ai_status": "unavailable" if request.consent_external_ai else "local_only", "usage": None}

    output = execute_workflow(frame, request, inspect_only=True)
    response_language = "ar" if re.search(r"[\u0600-\u06ff]", request.question) else "en"
    if re.search(r"\b(in arabic|respond in arabic)\b|بالعربية", request.question, re.I):
        response_language = "ar"
    elif re.search(r"\b(in english|respond in english)\b|بالإنجليزية", request.question, re.I):
        response_language = "en"
    aliases = {f"Field {index + 1}": name for index, name in enumerate(frame.columns)}
    tool_fields = {**{name: name for name in frame if request.share_column_names}, **aliases}
    # Explicit whole-column statistics need no model planning. More complex questions use tools.
    direct = None if request.steps else re.fullmatch(
        r"(?:please\s+)?(?:calculate\s+|show\s+|what is\s+)?(?:the\s+)?(?:sum|total|mean|average)\s+(?:of\s+)?(.+?)[.?!]?",
        request.question.strip(), re.IGNORECASE,
    )
    if direct:
        matches = [name for name in frame if name.casefold() == direct[1].casefold() and field_role(name, frame[name]) == "measure"]
        if len(matches) == 1:
            step = Step(tool="calculate_kpis", parameters={"column": matches[0]})
            fact = run_tool(frame, step.tool, step.parameters)
            fact["evidence_id"] = "step-3"
            output["evidence"].append(fact)
            output["plan"].append({"step": 3, "tool": step.tool, "parameters": step.parameters})
    structure = frame.attrs.get("structure", {})
    fields = [
        {
            "alias": alias,
            **({"name": str(name)[:120]} if request.share_column_names else {}),
            "type": str(frame[name].dtype),
            "role": field_role(name, frame[name]),
            "distinct": int(frame[name].nunique(dropna=True)),
            "missing": int(frame[name].isna().sum()),
        }
        for alias, name in aliases.items()
    ]

    async def ask(allow_tool: bool, tool_issue: bool = False) -> ProviderReply:
        context = build_private_context(
            request.question, output["evidence"], output["knowledge"][:3],
            share_labels=request.share_column_names,
            business_context=request.business_context, previous_questions=request.previous_questions,
        )
        context.update({
            "language": response_language,
            "mode": request.mode,
            "available_fields": fields,
            "structure": {key: structure[key] for key in ("header_row", "header_confidence", "inferred_headers") if key in structure},
        })
        if tool_issue:
            context["calculation_status"] = "The requested calculation was invalid and did not run. Explain what can be answered or ask a focused clarification."
        return await complete_with_provider(
            provider, ProviderRequest(question=request.question, mode=request.mode, context=context, model=model, allow_tool=allow_tool),
            {item["evidence_id"] for item in output["evidence"]}, timeout_seconds=GENERATION_SECONDS,
        )

    replies = []
    try:
        reply = await ask(not request.steps and len(output["evidence"]) == 2)
        replies.append(reply)
        calls = reply.tool_calls or ([reply.tool_call] if reply.tool_call is not None else [])
        if calls and not request.steps:
            tool_issue = False
            for call in calls[:3]:
                try:
                    step = _proposed_step(ToolProposal.model_validate(call), tool_fields, frame)
                    if step is None or any(item["tool"] == step.tool and item["parameters"] == step.parameters for item in output["plan"]):
                        continue
                    fact = run_tool(frame, step.tool, step.parameters)
                    index = len(output["evidence"]) + 1
                    fact["evidence_id"] = f"step-{index}"
                    output["evidence"].append(fact)
                    output["plan"].append({"step": index, "tool": step.tool, "parameters": step.parameters})
                except (ToolError, ValueError):
                    tool_issue = True
            if not tool_issue or not reply.answer:
                reply = await ask(False, tool_issue)
                replies.append(reply)
        if not (reply.answer or reply.interpretations or reply.clarification_questions):
            raise InvalidProviderResponse("AI provider returned no usable answer")
        output["ai_answer"] = reply.answer
        output["interpretation"] = [item.model_dump() for item in reply.interpretations]
        output["clarification_questions"] = reply.clarification_questions
        output["clarification_codes"] = ["other"] * len(reply.clarification_questions)
        output["story"] = {**_story(output["evidence"], request.question, reply.clarification_questions), "assumptions": output["assumptions"], "interpretation_status": "ai_interpreted"}
        status = "responded"
        output["limitations"] = []
    except (ProviderUnavailable, InvalidProviderResponse, ToolError, ValueError) as exc:
        if len(output["evidence"]) <= 2 and not request.steps:
            output = execute_workflow(frame, request)
        else:
            output["story"] = {**_story(output["evidence"], request.question, output["clarification_questions"]), "assumptions": output["assumptions"]}
        status = "failed"
        output["limitations"] = [str(exc) if isinstance(exc, ProviderUnavailable) else "AI provider did not return a usable answer. Local calculations remain available."]
    usage = {}
    for key in ("input_tokens", "output_tokens"):
        values = [getattr(reply, f"usage_{key}") for reply in replies]
        usage[key] = sum(value for value in values if value is not None) if any(value is not None for value in values) else None
    return {**output, "provider_state": "configured", "ai_status": status, "usage": usage}
