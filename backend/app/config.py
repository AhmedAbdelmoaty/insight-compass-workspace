"""Server settings. Process environment overrides the ignored local file."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

LOCAL_ENV = Path(__file__).resolve().parents[1] / ".env.local"


@lru_cache(maxsize=1)
def _local_settings() -> dict[str, str]:
    if not LOCAL_ENV.is_file():
        return {}
    settings: dict[str, str] = {}
    for line in LOCAL_ENV.read_text(encoding="utf-8-sig").splitlines():
        value = line.strip()
        if not value or value.startswith("#") or "=" not in value:
            continue
        name, contents = value.split("=", 1)
        if name.strip() in {"GEMINI_API_KEY", "GROQ_API_KEY", "GROQ_MODEL", "ANALYST_AI_PROVIDER", "ANALYST_AI_MODEL", "ANALYST_ALLOWED_ORIGINS", "ANALYST_TRUSTED_HOSTS"}:
            settings[name.strip()] = contents.strip().strip('"').strip("'")
    return settings


def setting(name: str) -> str:
    return os.environ.get(name, _local_settings().get(name, "")).strip()


def setting_list(name: str, defaults: list[str]) -> list[str]:
    configured = [item.strip() for item in setting(name).split(",") if item.strip()]
    return list(dict.fromkeys([*defaults, *configured]))
