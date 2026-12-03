"""Script generation through the Groq API (OpenAI-compatible chat completions).

Calls POST https://api.groq.com/openai/v1/chat/completions and returns the
assistant's text. Uses only the standard library. Rate limits (HTTP 429) are
waited out using the server's Retry-After header, because the free tier
allows few tokens per minute and a long script makes many requests.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from whatif.config import Settings

API_URL = "https://api.groq.com/openai/v1/chat/completions"
TIMEOUT_SECONDS = 120
# Seconds to wait before each retry when the server gives no Retry-After.
RETRY_DELAYS = (15, 45)
MAX_RETRY_WAIT = 180
USER_AGENT = "what-if-video-creator/0.1 (+https://github.com/yazoniplay/What-if-video-creator)"
TRANSIENT_HTTP = {408, 429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    """Raised when the Groq request fails or returns an unexpected shape."""


@dataclass(frozen=True)
class Message:
    role: str
    content: str


def _warn(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _api_error_message(error: urllib.error.HTTPError) -> str:
    """Best-effort extraction of the API's own error text (never the request)."""
    try:
        raw = error.read().decode("utf-8", errors="replace").strip()
    except (AttributeError, OSError):
        return ""
    try:
        detail = json.loads(raw).get("error", {})
        message = detail.get("message") if isinstance(detail, dict) else None
        if isinstance(message, str):
            return message.strip()[:300]
    except (ValueError, AttributeError):
        pass
    # Not Groq's JSON error shape (e.g. a Cloudflare block page): show a short
    # plain-text snippet so the cause is visible in the log.
    return " ".join(raw.split())[:200]


def _retry_wait(error: urllib.error.HTTPError | None, attempt: int) -> float:
    wait = float(RETRY_DELAYS[attempt])
    header = error.headers.get("Retry-After") if error is not None else None
    if header:
        try:
            wait = max(wait, float(header))
        except ValueError:
            pass
    return min(wait, MAX_RETRY_WAIT)


def _post(settings: Settings, body: bytes) -> dict:
    request = urllib.request.Request(
        API_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {settings.groq_api_key}",
            "Content-Type": "application/json",
            # Groq sits behind Cloudflare, which rejects urllib's default
            # "Python-urllib" user agent with HTTP 403 (error code 1010).
            "User-Agent": USER_AGENT,
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def run_model(settings: Settings, messages: list[Message]) -> str:
    body = json.dumps(
        {
            "model": settings.llm_model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
    ).encode("utf-8")

    # Keep transport retries bounded. An empty assistant message is a separate,
    # occasional provider response; retry it once without consuming the HTTP retry
    # budget or triggering the script-level validation retry.
    attempts = len(RETRY_DELAYS) + 1
    attempt = 0
    empty_response_retried = False
    while attempt < attempts:
        try:
            payload = _post(settings, body)
            try:
                choice = payload["choices"][0]
                message = choice["message"]
                text = message.get("content") if isinstance(message, dict) else None
                finish_reason = choice.get("finish_reason")
            except (KeyError, IndexError, TypeError):
                text = None
                finish_reason = None

            if isinstance(text, str) and text.strip():
                return text

            if not empty_response_retried:
                empty_response_retried = True
                wait = RETRY_DELAYS[0]
                _warn(
                    "  Groq returned an empty assistant message"
                    + (f" (finish_reason={finish_reason})" if finish_reason else "")
                    + f"; retrying once in {wait:g}s"
                )
                time.sleep(wait)
                continue

            reason = f" (finish_reason={finish_reason})" if finish_reason else ""
            raise LLMError(
                "Groq returned an empty assistant message after one retry"
                + reason
                + ". No chapter validation retry was used."
            )
        except urllib.error.HTTPError as error:
            detail = _api_error_message(error)
            if error.code in TRANSIENT_HTTP and attempt < attempts - 1:
                wait = _retry_wait(error, attempt)
                _warn(
                    f"  Groq HTTP {error.code}; retry {attempt + 1}/{attempts - 1} "
                    f"in {wait:g}s"
                )
                attempt += 1
                time.sleep(wait)
                continue
            if error.code in (400, 404):
                raise LLMError(
                    f"Groq rejected the request for model {settings.llm_model} "
                    f"(HTTP {error.code}): {detail or 'no detail'}. If the model was "
                    "retired, set LLM_MODEL to a current one from console.groq.com/docs/models."
                ) from error
            suffix = f": {detail}" if detail else ""
            raise LLMError(f"Groq returned HTTP {error.code}{suffix}") from error
        except (TimeoutError, urllib.error.URLError, ConnectionError) as error:
            if attempt < attempts - 1:
                wait = _retry_wait(None, attempt)
                _warn(
                    f"  Groq request failed ({error!r}); retry {attempt + 1}/"
                    f"{attempts - 1} in {wait:g}s"
                )
                attempt += 1
                time.sleep(wait)
                continue
            raise LLMError(
                f"Groq request failed after {attempts} attempts: {error!r}"
            ) from error
        except json.JSONDecodeError as error:
            raise LLMError(f"Groq returned invalid JSON: {error}") from error

    raise LLMError(f"Groq request failed after {attempts} attempts")
