"""Reads and validates configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

REQUIRED_KEYS = ("GROQ_API_KEY", "CARTESIA_API_KEY")

# Groq's recommended replacement for the deprecated Llama 3.3 70B Versatile.
DEFAULT_LLM_MODEL = "openai/gpt-oss-120b"


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    cartesia_api_key: str
    llm_model: str


def load_settings(env: dict[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env
    missing = [key for key in REQUIRED_KEYS if not source.get(key, "").strip()]
    if missing:
        raise ConfigError(
            "Missing required environment variables: " + ", ".join(missing)
        )
    return Settings(
        groq_api_key=source["GROQ_API_KEY"].strip(),
        cartesia_api_key=source["CARTESIA_API_KEY"].strip(),
        llm_model=source.get("LLM_MODEL", "").strip() or DEFAULT_LLM_MODEL,
    )
