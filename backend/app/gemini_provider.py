"""Official Google Gen AI SDK adapter. No file contents or credentials leave this module."""

from __future__ import annotations

import asyncio
import json
import logging

logger = logging.getLogger(__name__)

from google import genai
from google.genai import errors, types

from backend.app.ai_provider import (
    InvalidProviderResponse,
    ProviderReply,
    ProviderRequest,
    ProviderUnavailable,
    ToolProposal,
)
from backend.app.config import setting


class GeminiProvider:
    def __init__(self, api_key: str | None = None):
        self._key = api_key if api_key is not None else setting("GEMINI_API_KEY")
        self._input_tokens = 0
        self._output_tokens = 0
        self._usage_reported = False

    async def _generate(self, request: ProviderRequest, schema: type, instruction: str):
        if not self._key:
            raise ProviderUnavailable("Gemini API key is not configured")
        context = {key: value for key, value in request.context.items() if key != "instruction"}
        config = types.GenerateContentConfig(
            system_instruction=f"{request.context.get('instruction', '')}\n{instruction}",
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.2,
            max_output_tokens=max(4096, request.max_output_tokens),
        )
        for attempt in range(3):
            try:
                async with genai.Client(api_key=self._key, http_options=types.HttpOptions(timeout=60000)).aio as client:
                    response = await client.models.generate_content(
                        model=request.model,
                        contents=json.dumps(context, ensure_ascii=False, allow_nan=False),
                        config=config,
                    )
                break
            except errors.APIError as exc:
                logger.warning("Gemini attempt %s failed: HTTP %s", attempt + 1, exc.code)
                if exc.code in {429, 500, 502, 503, 504} and attempt < 2:
                    await asyncio.sleep(2 * 2**attempt)
                    continue
                raise ProviderUnavailable(f"Gemini request failed (HTTP {exc.code})") from exc
            except (OSError, TimeoutError) as exc:
                if attempt < 2:
                    await asyncio.sleep(2 * 2**attempt)
                    continue
                raise ProviderUnavailable("Gemini service is unavailable") from exc
            except Exception as exc:
                raise ProviderUnavailable("Gemini request could not be completed") from exc
        usage = response.usage_metadata
        if usage:
            self._usage_reported = True
            self._input_tokens += usage.prompt_token_count or 0
            self._output_tokens += usage.candidates_token_count or 0
        parsed = response.parsed
        if parsed is None:
            text = response.text
            if not text or len(text) > 32_000:
                raise InvalidProviderResponse("Gemini returned no usable structured response")
            try:
                parsed = json.loads(text)
            except (TypeError, ValueError) as exc:
                reason = response.candidates[0].finish_reason if response.candidates else "unknown"
                raise InvalidProviderResponse(f"Gemini returned invalid JSON (finish reason: {reason})") from exc
        try:
            return schema.model_validate(parsed)
        except ValueError as exc:
            raise InvalidProviderResponse("Gemini returned an invalid response schema") from exc

    async def propose_tool(self, request: ProviderRequest) -> ToolProposal:
        return await self._generate(
            request,
            ToolProposal,
            "Choose at most one useful read-only registered analytical tool. Use exact supplied available_fields aliases for tool parameters; when real column names are available use them to infer business meaning. For a dataset meaning question, choose none unless a calculation is necessary. Request clarification with tool=none if a consequential metric or aggregation is undefined. Never request cleaning execution.",
        )

    async def complete(self, request: ProviderRequest) -> ProviderReply:
        try:
            reply = await self._generate(
                request,
                ProviderReply,
            "Answer the user directly, including dataset meaning when asked. Return evidence-backed observations as hypotheses where inferred, recommendations, limitations, or clarification questions. Each interpretation must cite existing evidence IDs. Use numbers only when directly supported by computed evidence; never invent numbers. Answer naturally and directly, without internal tool names or evidence IDs in the prose. Respond in the language specified by context.language. Suggest cleaning choices only as recommendations requiring confirmation; never claim cleaning ran.",
        )
        except InvalidProviderResponse:
            # A malformed structured response gets one fresh generation.
            reply = await self._generate(
                request, ProviderReply,
                "Return valid JSON matching the response schema. Answer the question directly using computed evidence and existing evidence IDs. Do not invent facts."
            )
        reply.usage_input_tokens = self._input_tokens if self._usage_reported else None
        reply.usage_output_tokens = self._output_tokens if self._usage_reported else None
        return reply
