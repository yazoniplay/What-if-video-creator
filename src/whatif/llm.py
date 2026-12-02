"""Script generation through Cloudflare Workers AI.

Calls POST /accounts/{account_id}/ai/run/{model} and returns the model's
text response. Uses only the standard library so the pipeline has no
runtime dependencies for this stage.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from whatif.config import Settings

API_BASE = "https://api.cloudflare.com/client/v4"
TIMEOUT_SECONDS = 150
RETRY_DELAYS = (2, 5, 10)  # seconds before each retry of a transient failure
TRANSIENT_HTTP = {408, 429, 500, 502, 503, 504}
# Models that reason before answering unless told not to. Reasoning only slows
# JSON generation down, so it is switched off for them.
THINKING_TOGGLE_MODELS = {"@cf/zai-org/glm-4.7-flash"}


class LLMError(RuntimeError):
    """Raised when the Workers AI request fails or returns an unexpected shape."""


@dataclass(frozen=True)
class Message:
    role: str
    content: str


def _warn(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _post(settings: Settings, body: bytes) -> dict:
    url = (
        f"{API_BASE}/accounts/{settings.cloudflare_account_id}"
        f"/ai/run/{settings.llm_model}"
    )
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {settings.cloudflare_api_token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def run_model(settings: Settings, messages: list[Message]) -> str:
    payload: dict = {
        "messages": [{"role": m.role, "content": m.content} for m in messages]
    }
    if settings.llm_model in THINKING_TOGGLE_MODELS:
        payload["enable_thinking"] = False
    body = json.dumps(payload).encode("utf-8")

    attempts = len(RETRY_DELAYS) + 1
    for attempt in range(attempts):
        try:
            result_payload = _post(settings, body)
            break
        except urllib.error.HTTPError as error:
            if error.code == 410:
                raise LLMError(
                    f"Model {settings.llm_model} has been retired (HTTP 410). "
                    "Set LLM_MODEL to a current model from the Workers AI catalog."
                ) from error
            if error.code in TRANSIENT_HTTP and attempt < attempts - 1:
                _warn(
                    f"  Workers AI HTTP {error.code}; retry {attempt + 1}/{attempts - 1} "
                    f"in {RETRY_DELAYS[attempt]}s"
                )
                time.sleep(RETRY_DELAYS[attempt])
                continue
            raise LLMError(f"Workers AI returned HTTP {error.code}") from error
        except (TimeoutError, urllib.error.URLError, ConnectionError) as error:
            if attempt < attempts - 1:
                _warn(
                    f"  Workers AI request failed ({error!r}); retry {attempt + 1}/"
                    f"{attempts - 1} in {RETRY_DELAYS[attempt]}s"
                )
                time.sleep(RETRY_DELAYS[attempt])
                continue
            raise LLMError(
                f"Workers AI request failed after {attempts} attempts: {error!r}"
            ) from error
        except json.JSONDecodeError as error:
            raise LLMError(f"Workers AI returned invalid JSON: {error}") from error

    if not result_payload.get("success", False):
        raise LLMError(f"Workers AI reported failure: {result_payload.get('errors')}")

    result = result_payload.get("result") or {}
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
