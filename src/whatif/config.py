"""Reads and validates configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

REQUIRED_KEYS = ("LLM_API_KEY", "CARTESIA_API_KEY")


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


@dataclass(frozen=True)
class Settings:
    llm_api_key: str
    cartesia_api_key: str


def load_settings(env: dict[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env
    missing = [key for key in REQUIRED_KEYS if not source.get(key, "").strip()]
    if missing:
        raise ConfigError(
            "Missing required environment variables: " + ", ".join(missing)
        )
    return Settings(
        llm_api_key=source["LLM_API_KEY"].strip(),
        cartesia_api_key=source["CARTESIA_API_KEY"].strip(),
    )
