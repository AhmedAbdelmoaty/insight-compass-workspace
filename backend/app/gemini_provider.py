"""Gemini transport with a single retry budget per generation."""

from __future__ import annotations

import asyncio
import json
import logging
import re

import httpx
from google import genai
from google.genai import errors, types

from backend.app.ai_provider import InvalidProviderResponse, ProviderReply, ProviderRequest, ProviderUnavailable, ToolProposal
from backend.app.config import setting

logger = logging.getLogger(__name__)
ATTEMPT_SECONDS = 24
GENERATION_SECONDS = 51
RETRYABLE = {408, 500, 502, 503, 504, 529}
TOOL_NAMES = list(ToolProposal.model_json_schema()["properties"]["tool"]["enum"])
TOOL = types.Tool(function_declarations=[types.FunctionDeclaration(
    name="analyze_data",
    description="Run a validated calculation when existing evidence cannot answer the question. For a complete analysis request, choose up to three complementary calculations in one response. Use exact field aliases. Whole-column statistics use calculate_kpis. Group comparisons need group_field and operation.",
    parameters_json_schema={
        "type": "object",
        "properties": {
            "tool": {"type": "string", "enum": [name for name in TOOL_NAMES if name != "none"]},
            **{key: {"type": "string"} for key in ("first_field", "second_field", "group_field", "date_field")},
            "operation": {"type": "string", "enum": ["count", "sum", "mean"]},
            "period": {"type": "string", "enum": ["month", "quarter", "year"]},
        },
        "required": ["tool"],
    },
)])


class GeminiProvider:
    def __init__(self, api_key: str | None = None):
        self._key = api_key if api_key is not None else setting("GEMINI_API_KEY")

    async def complete(self, request: ProviderRequest) -> ProviderReply:
        if not self._key:
            raise ProviderUnavailable("Gemini API key is not configured")
        context = {key: value for key, value in request.context.items() if key != "instruction"}
        config = types.GenerateContentConfig(
            system_instruction=(
                f"{request.context.get('instruction', '')}\n"
                "Answer in the language of the user's latest question unless they explicitly request another language. If you need calculations, request up to three registered tools together. "
                "Use only computed evidence. Leave computed figures to the application's results display. "
                "Explain the meaning, method, and limitations without restating numbers or internal evidence IDs. "
                "Never claim that a calculation ran unless its result is in the evidence."
            ),
            max_output_tokens=request.max_output_tokens,
            tools=[TOOL] if request.allow_tool else None,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            thinking_config=types.ThinkingConfig(thinking_level="MINIMAL") if re.match(r"gemini-3(?:[.\-])", request.model) and "flash" in request.model else None,
        )
        payload = json.dumps(context, ensure_ascii=False, allow_nan=False)
        if len(payload.encode("utf-8")) > 48_000:
            raise InvalidProviderResponse("Gemini context exceeded its size limit")
        options = types.HttpOptions(timeout=ATTEMPT_SECONDS * 1000, retry_options=types.HttpRetryOptions(attempts=1))
        async with genai.Client(api_key=self._key, vertexai=False, http_options=options).aio as client:
            for attempt in range(2):
                try:
                    async with asyncio.timeout(ATTEMPT_SECONDS):
                        response = await client.models.generate_content(model=request.model, contents=payload, config=config)
                    break
                except errors.APIError as exc:
                    logger.warning("Gemini attempt %s returned HTTP %s", attempt + 1, exc.code)
                    if exc.code == 429:
                        detail = str(exc).lower()
                        message = "Gemini quota exhausted" if "quota" in detail or "resource_exhausted" in detail else "Gemini rate limited"
                        raise ProviderUnavailable(f"{message} (HTTP 429)") from exc
                    if exc.code not in RETRYABLE or attempt:
                        raise ProviderUnavailable(f"Gemini request failed (HTTP {exc.code})") from exc
                except (httpx.TransportError, OSError, TimeoutError) as exc:
                    if attempt:
                        raise ProviderUnavailable("Gemini connection failed or timed out") from exc
                await asyncio.sleep(0.75)

        calls = response.function_calls or []
        if calls:
            parts = response.candidates[0].content.parts if response.candidates and response.candidates[0].content else []
            text = "\n".join(part.text for part in (parts or []) if part.text and not part.thought).strip()
        else:
            text = (response.text or "").strip()
        tool_calls = [call.args for call in calls[:3] if request.allow_tool and call.name == "analyze_data" and isinstance(call.args, dict)]
        if not text and not tool_calls and not calls:
            raise InvalidProviderResponse("Gemini returned no usable answer")
        usage = response.usage_metadata
        return ProviderReply(
            answer=text[:6000] or None,
            tool_call=tool_calls[0] if len(tool_calls) == 1 else None,
            tool_calls=tool_calls if len(tool_calls) > 1 else [],
            usage_input_tokens=usage.prompt_token_count if usage else None,
            usage_output_tokens=usage.candidates_token_count if usage else None,
        )
