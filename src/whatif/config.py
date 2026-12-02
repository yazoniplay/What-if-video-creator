"""Reads and validates configuration from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

REQUIRED_KEYS = (
    "CLOUDFLARE_ACCOUNT_ID",
    "CLOUDFLARE_API_TOKEN",
    "CARTESIA_API_KEY",
)

DEFAULT_LLM_MODEL = "@cf/nvidia/nemotron-3-120b-a12b"


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


@dataclass(frozen=True)
class Settings:
    cloudflare_account_id: str
    cloudflare_api_token: str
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
        cloudflare_account_id=source["CLOUDFLARE_ACCOUNT_ID"].strip(),
        cloudflare_api_token=source["CLOUDFLARE_API_TOKEN"].strip(),
        cartesia_api_key=source["CARTESIA_API_KEY"].strip(),
        llm_model=source.get("LLM_MODEL", "").strip() or DEFAULT_LLM_MODEL,
    )
