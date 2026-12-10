"""Minimal live Gemini connectivity check; never prints credentials or prompt content."""

from __future__ import annotations

import sys

from google import genai
from google.genai import errors, types

from backend.app.config import setting


def main() -> int:
    key = setting("GEMINI_API_KEY")
    model = setting("ANALYST_AI_MODEL")
    if not key or not model:
        print("Gemini is not configured: set GEMINI_API_KEY and ANALYST_AI_MODEL server-side.")
        return 2
    try:
        with genai.Client(api_key=key, http_options=types.HttpOptions(timeout=15000)) as client:
            response = client.models.generate_content(
                model=model,
                contents="Reply with the word ready.",
                config=types.GenerateContentConfig(max_output_tokens=160, temperature=0),
            )
        if not response.text:
            reason = response.candidates[0].finish_reason if response.candidates else None
            print(f"Gemini returned no text; finish reason: {reason}")
            return 1
        print(f"Gemini responded using {model}; total tokens: {getattr(response.usage_metadata, 'total_token_count', None)}")
        return 0
    except errors.APIError as exc:
        print(f"Gemini API error: HTTP {exc.code}")
        return 1
    except Exception as exc:
        print(f"Gemini connectivity error: {type(exc).__name__}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
