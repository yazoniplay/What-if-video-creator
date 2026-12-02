"""Tavily-backed factual research for each script chapter."""
from __future__ import annotations
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from whatif.config import Settings

class ResearchError(RuntimeError):
    """Raised when factual research cannot be completed."""

@dataclass(frozen=True)
class Source:
    title: str
    url: str
    content: str

def search(settings: Settings, query: str, max_results: int = 5) -> list[Source]:
    if not settings.tavily_api_key:
        raise ResearchError("TAVILY_API_KEY is required. Add it as a GitHub Actions secret.")
    body = json.dumps({"api_key": settings.tavily_api_key, "query": query, "search_depth": "basic", "max_results": max_results, "include_answer": False, "include_raw_content": False}).encode("utf-8")
    request = urllib.request.Request("https://api.tavily.com/search", data=body, method="POST", headers={"Content-Type": "application/json", "User-Agent": "what-if-video-creator/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:250]
        raise ResearchError(f"Tavily returned HTTP {error.code}: {detail}") from error
    except (TimeoutError, urllib.error.URLError, json.JSONDecodeError) as error:
        raise ResearchError(f"Tavily search failed: {error}") from error
    sources = []
    for item in payload.get("results", []):
        if not isinstance(item, dict):
            continue
        title, url, content = item.get("title"), item.get("url"), item.get("content")
        if all(isinstance(value, str) and value.strip() for value in (title, url, content)):
            sources.append(Source(title.strip(), url.strip(), content.strip()[:1800]))
    if not sources:
        raise ResearchError("Tavily returned no usable sources; refusing to draft an unresearched chapter.")
    return sources

def format_sources(sources: list[Source]) -> str:
    return "\n\n".join(f"[{i}] {s.title}\nURL: {s.url}\nEvidence summary: {s.content}" for i, s in enumerate(sources, 1))
