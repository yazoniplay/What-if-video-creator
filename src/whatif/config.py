"""Reads and validates configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

REQUIRED_KEYS = ("GROQ_API_KEY", "CARTESIA_API_KEY")
DEFAULT_CARTESIA_VOICE_ID = "0dbf0e38-5ffc-4074-a498-f9bc6a002ac0"
DEFAULT_GIRL_VOICE_IDS = (
    "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4",
    "5f21130c-c643-4e44-8d24-e0a63f32e4e2",
    "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
)
DEFAULT_BOY_VOICE_IDS = (
    "30894953-bcce-41fe-892c-15ce19c843ff",
    "b24f41fd-00a3-4cd8-992a-a0c9f13f3ef1",
)
DEFAULT_CARTESIA_MODEL = "sonic-3.6"
DEFAULT_LLM_MODEL = "openai/gpt-oss-120b"


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    cartesia_api_key: str
    llm_model: str
    cartesia_api_key_secondary: str = ""
    cartesia_api_key_tertiary: str = ""
    tavily_api_key: str = ""
    cartesia_voice_id: str = DEFAULT_CARTESIA_VOICE_ID
    cartesia_model: str = DEFAULT_CARTESIA_MODEL
    girl_voice_ids: tuple[str, ...] = DEFAULT_GIRL_VOICE_IDS
    boy_voice_ids: tuple[str, ...] = DEFAULT_BOY_VOICE_IDS

    @property
    def cartesia_keys(self) -> tuple[tuple[str, str], ...]:
        """Cartesia keys in the order they are tried: (name, key), skipping any that are not set."""
        named = (("primary", self.cartesia_api_key), ("secondary", self.cartesia_api_key_secondary),
                 ("tertiary", self.cartesia_api_key_tertiary))
        return tuple((name, key) for name, key in named if key)


def load_settings(env: dict[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env
    missing = [key for key in REQUIRED_KEYS if not source.get(key, "").strip()]
    if missing:
        raise ConfigError("Missing required environment variables: " + ", ".join(missing))
    return Settings(
        groq_api_key=source["GROQ_API_KEY"].strip(),
        cartesia_api_key=source["CARTESIA_API_KEY"].strip(),
        cartesia_api_key_secondary=source.get("CARTESIA_API_KEY_SECONDARY", "").strip(),
        cartesia_api_key_tertiary=source.get("CARTESIA_API_KEY_TERTIARY", "").strip(),
        llm_model=source.get("LLM_MODEL", "").strip() or DEFAULT_LLM_MODEL,
        tavily_api_key=source.get("TAVILY_API_KEY", "").strip(),
        cartesia_voice_id=source.get("CARTESIA_VOICE_ID", "").strip() or DEFAULT_CARTESIA_VOICE_ID,
        cartesia_model=source.get("CARTESIA_MODEL", "").strip() or DEFAULT_CARTESIA_MODEL,
        girl_voice_ids=tuple(
            value.strip() for value in source.get("CARTESIA_GIRL_VOICE_IDS", "").split(",") if value.strip()
        ) or DEFAULT_GIRL_VOICE_IDS,
        boy_voice_ids=tuple(
            value.strip() for value in source.get("CARTESIA_BOY_VOICE_IDS", "").split(",") if value.strip()
        ) or DEFAULT_BOY_VOICE_IDS,
    )
