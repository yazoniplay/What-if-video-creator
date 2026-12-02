"""Reads and validates configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

REQUIRED_KEYS = ("GROQ_API_KEY", "CARTESIA_API_KEY")
DEFAULT_CARTESIA_VOICE_ID = "a5136bf9-224c-4d76-b823-52bd5efcffcc"
DEFAULT_GIRL_VOICE_ID = "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4"
DEFAULT_BOY_VOICE_ID = "b24f41fd-00a3-4cd8-992a-a0c9f13f3ef1"
DEFAULT_CARTESIA_MODEL = "sonic-3.6"
DEFAULT_LLM_MODEL = "openai/gpt-oss-120b"


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    cartesia_api_key: str
    llm_model: str
    tavily_api_key: str = ""
    cartesia_voice_id: str = DEFAULT_CARTESIA_VOICE_ID
    cartesia_model: str = DEFAULT_CARTESIA_MODEL
    girl_voice_id: str = DEFAULT_GIRL_VOICE_ID
    boy_voice_id: str = DEFAULT_BOY_VOICE_ID


def load_settings(env: dict[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env
    missing = [key for key in REQUIRED_KEYS if not source.get(key, "").strip()]
    if missing:
        raise ConfigError("Missing required environment variables: " + ", ".join(missing))
    return Settings(
        groq_api_key=source["GROQ_API_KEY"].strip(),
        cartesia_api_key=source["CARTESIA_API_KEY"].strip(),
        llm_model=source.get("LLM_MODEL", "").strip() or DEFAULT_LLM_MODEL,
        tavily_api_key=source.get("TAVILY_API_KEY", "").strip(),
        cartesia_voice_id=source.get("CARTESIA_VOICE_ID", "").strip() or DEFAULT_CARTESIA_VOICE_ID,
        cartesia_model=source.get("CARTESIA_MODEL", "").strip() or DEFAULT_CARTESIA_MODEL,
        girl_voice_id=source.get("CARTESIA_GIRL_VOICE_ID", "").strip() or DEFAULT_GIRL_VOICE_ID,
        boy_voice_id=source.get("CARTESIA_BOY_VOICE_ID", "").strip() or DEFAULT_BOY_VOICE_ID,
    )
