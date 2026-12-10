"""Privacy-bounded provider contract; Gemini transport is server-side only."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, Field

from backend.app.config import setting
from backend.app.runtime_instructions import ANALYST_INSTRUCTIONS


class ProviderUnavailable(RuntimeError):
    pass


class InvalidProviderResponse(RuntimeError):
    pass


class ProviderRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    mode: Literal["analyst", "thinking"]
    context: dict
    model: str = Field(min_length=1, max_length=100)
    max_output_tokens: int = Field(default=800, ge=100, le=2000)
    allow_tool: bool = False


class Interpretation(BaseModel):
    kind: Literal["hypothesis", "recommendation", "limitation"]
    text: str = Field(min_length=3, max_length=1000)
    evidence_ids: list[str] = Field(min_length=1, max_length=4)


class ProviderReply(BaseModel):
    answer: str | None = Field(default=None, max_length=6000)
    tool_call: dict | None = None
    tool_calls: list[dict] = Field(default_factory=list, max_length=3)
    interpretations: list[Interpretation] = Field(default_factory=list, max_length=6)
    clarification_questions: list[Annotated[str, Field(max_length=250)]] = Field(default_factory=list, max_length=3)
    usage_input_tokens: int | None = Field(default=None, ge=0)
    usage_output_tokens: int | None = Field(default=None, ge=0)


class ToolProposal(BaseModel):
    """One read-only analytical tool request using redacted field aliases."""

    tool: Literal["none", "describe_column", "group_and_aggregate", "analyze_trends", "detect_outliers", "analyze_distribution", "analyze_correlation", "analyze_variance", "discover_insights", "calculate_kpis"] = "none"
    first_field: str | None = None
    second_field: str | None = None
    group_field: str | None = None
    date_field: str | None = None
    operation: Literal["count", "sum", "mean"] | None = None
    period: Literal["month", "quarter", "year"] = "month"
    clarification_question: str | None = Field(default=None, max_length=250)


class AnalysisProvider(Protocol):
    async def complete(self, request: ProviderRequest) -> ProviderReply:
        """Return an answer or a proposed read-only calculation."""


class UnconfiguredProvider:
    async def complete(self, request: ProviderRequest) -> ProviderReply:
        raise ProviderUnavailable("AI analysis is not connected")


def provider_state() -> dict:
    """Configuration readiness does not prove a live request succeeds."""
    has_key = bool(setting("GEMINI_API_KEY"))
    model = setting("ANALYST_AI_MODEL")
    groq = bool(setting("GROQ_API_KEY"))
    enabled = bool(has_key and model) or groq
    return {
        "state": "configured" if enabled else "missing_key" if not has_key else "missing_model",
        "provider": "groq" if groq and (setting("ANALYST_AI_PROVIDER") == "groq" or not (has_key and model)) else "gemini",
        "model": model or (setting("GROQ_MODEL") or "openai/gpt-oss-120b" if groq else None),
        "calls_enabled": enabled,
        "consent_required": True,
    }


def _private_result(tool: str, result: dict, *, share_labels: bool) -> dict:
    """Allow computed aggregates only; redact column/group labels by default."""
    safe: dict = {}
    for key in ("rows", "duplicate_rows", "non_missing", "missing", "distinct", "sum", "mean", "median", "min", "max", "std_sample", "paired_rows", "pearson_r", "outlier_count", "lower_bound", "upper_bound", "total_difference", "mean_difference", "total_groups", "used_rows", "rows_before", "rows_after", "removed_rows"):
        value = result.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            safe[key] = value
    if "groups" in result:
        safe["groups"] = [{"label": f"Group {index + 1}", "value": row.get("value"), "share_percent": row.get("share_percent")} for index, row in enumerate(result["groups"][:10])]
    if "periods" in result:
        safe["periods"] = [{"period": row.get("period"), "value": row.get("value"), "growth_percent": row.get("growth_percent")} for row in result["periods"][-24:]]
    if "columns" in result:
        safe["columns"] = [{"label": str(row.get("name")) if share_labels else f"Field {index + 1}", "type": row.get("type")} for index, row in enumerate(result["columns"][:100])]
    if "missing_by_column" in result:
        safe["missing_by_column"] = [{"label": str(name) if share_labels else f"Field {index + 1}", "count": count} for index, (name, count) in enumerate(result["missing_by_column"].items())]
    for key in ("inconsistent_category_groups", "invalid_numeric_by_column"):
        if key in result:
            safe[key] = [{"label": str(name) if share_labels else f"Field {index + 1}", "count": count} for index, (name, count) in enumerate(result[key].items())]
    for key in ("operation", "period", "method"):
        if isinstance(result.get(key), str):
            safe[key] = result[key][:120]
    if share_labels:
        for key in ("column", "metric", "first", "second"):
            if isinstance(result.get(key), str):
                safe[key] = result[key][:120]
    safe["tool"] = tool
    return safe


def _redact_user_text(value: str) -> str:
    """Remove common direct identifiers from consented free text before transmission."""
    value = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "[email redacted]", value)
    value = re.sub(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b", "[id redacted]", value)
    value = re.sub(r"https?://\S+", "[url redacted]", value)
    value = re.sub(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)", "[number redacted]", value)
    value = re.sub(r"\b\d{6,}\b", "[number redacted]", value)
    return value


def build_private_context(question: str, evidence: list[dict], knowledge: list[dict], *, share_labels: bool = False, business_context: str | None = None, previous_questions: list[str] | None = None) -> dict:
    """Minimal computed context; caller must authorize any later external transmission."""
    if len(question) > 1000 or len(evidence) > 5 or len(knowledge) > 3 or len(business_context or "") > 500 or len(previous_questions or []) > 3:
        raise ValueError("AI context exceeds the configured limits")
    facts = []
    for index, item in enumerate(evidence):
        provenance = item["provenance"]
        facts.append({
            "evidence_id": item.get("evidence_id", f"step-{index + 1}"),
            "result": _private_result(item["tool"], item["result"], share_labels=share_labels),
            "scope": {"source_rows": provenance["source_rows"], "filtered_rows": provenance["filtered_rows"]},
            "missing_treatment": provenance.get("missing_treatment"),
            "limitations": provenance.get("limitations", [])[:5],
        })
    context = {
        "instruction": ANALYST_INSTRUCTIONS,
        "question": _redact_user_text(question),
        "business_context": _redact_user_text(business_context) if business_context else None,
        "previous_questions": [_redact_user_text(value[:200]) for value in (previous_questions or [])],
        "computed_evidence": facts,
        "relevant_guidance": [{"id": item["id"], "guidance": item["guidance"], "source": item["source"]} for item in knowledge],
    }
    if len(json.dumps(context, ensure_ascii=False, default=str).encode("utf-8")) > 32_000:
        raise ValueError("Computed context is too large for the configured model boundary")
    return context


def validate_provider_reply(reply: ProviderReply, evidence_ids: set[str]) -> ProviderReply:
    valid = [item for item in reply.interpretations if set(item.evidence_ids) <= evidence_ids]
    if reply.interpretations and not valid and not reply.clarification_questions and not reply.answer and not reply.tool_call:
        raise InvalidProviderResponse("Provider referenced evidence outside this analysis")
    return reply.model_copy(update={"interpretations": valid})


_NUMBER = re.compile(r"(?<!\w)[+-]?\d+(?:[.,٬٫]\d+)*(?!\w)")


def _grounded_prose(answer: str, context: dict) -> str | None:
    """Keep useful prose when a sentence introduces an unsupported numeral."""
    source = {key: context.get(key) for key in ("question", "previous_questions", "available_fields", "structure", "computed_evidence")}
    def normalize(value: str) -> str:
        return "".join(str(int(ch)) if ch.isdecimal() else ch for ch in value.replace("٬", ",").replace("٫", "."))

    known = {normalize(value) for value in _NUMBER.findall(json.dumps(source, ensure_ascii=False))}
    parts = re.split(r"(?<=[.!?؟])\s+|\n+", answer)
    valid = [part for part in parts if all(normalize(value) in known for value in _NUMBER.findall(part))]
    return "\n".join(valid).strip() or None


async def complete_with_provider(provider: AnalysisProvider, request: ProviderRequest, evidence_ids: set[str], *, timeout_seconds: float = 200.0) -> ProviderReply:
    """Adapter-independent timeout and evidence checks."""
    if not 1 <= timeout_seconds <= 240:
        raise ValueError("Provider timeout is outside the supported range")
    try:
        reply = await asyncio.wait_for(provider.complete(request), timeout=timeout_seconds)
    except TimeoutError as exc:
        raise ProviderUnavailable("AI provider timed out") from exc
    try:
        validated = validate_provider_reply(ProviderReply.model_validate(reply), evidence_ids)
        if validated.answer:
            return validated.model_copy(update={"answer": _grounded_prose(validated.answer, request.context)})
        return validated
    except ValueError as exc:
        raise InvalidProviderResponse("AI provider returned an invalid answer") from exc
