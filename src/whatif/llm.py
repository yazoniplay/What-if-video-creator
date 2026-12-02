"""Script generation through Cloudflare Workers AI.

Calls POST /accounts/{account_id}/ai/run/{model} and returns the model's
text response. Uses only the standard library so the pipeline has no
runtime dependencies for this stage.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from whatif.config import Settings

API_BASE = "https://api.cloudflare.com/client/v4"
TIMEOUT_SECONDS = 120


class LLMError(RuntimeError):
    """Raised when the Workers AI request fails or returns an unexpected shape."""


@dataclass(frozen=True)
class Message:
    role: str
    content: str


def run_model(settings: Settings, messages: list[Message]) -> str:
    url = (
        f"{API_BASE}/accounts/{settings.cloudflare_account_id}"
        f"/ai/run/{settings.llm_model}"
    )
    body = json.dumps(
        {"messages": [{"role": m.role, "content": m.content} for m in messages]}
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {settings.cloudflare_api_token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 410:
            raise LLMError(
                f"Model {settings.llm_model} has been retired (HTTP 410). "
                "Set LLM_MODEL to a current model from the Workers AI catalog."
            ) from error
        raise LLMError(f"Workers AI returned HTTP {error.code}") from error
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        raise LLMError(f"Workers AI request failed: {error}") from error

    if not payload.get("success", False):
        raise LLMError(f"Workers AI reported failure: {payload.get('errors')}")

    result = payload.get("result") or {}
    text = result.get("response")
    if not isinstance(text, str):
        # OpenAI-style shape used by some newer models.
        try:
            text = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            text = None
    if not isinstance(text, str) or not text.strip():
        raise LLMError("Workers AI response had no text in result.response")
    return text
