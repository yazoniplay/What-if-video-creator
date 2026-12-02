"""Turns a "what if" topic into validated, structured beats."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from whatif import llm
from whatif.config import Settings

SYSTEM_PROMPT = """You write scripts for short animated "what if" explainer videos.
Characters are simple round-headed stick figures. Each beat is one short scene.

Return ONLY a JSON object, no prose and no code fences, in this shape:
{
  "title": string,
  "beats": [
    {
      "narration": string,        // 1-2 short spoken sentences
      "emphasis": [string],       // 1-2 words copied EXACTLY from this beat's narration
      "setting": string,          // where the scene happens, e.g. "hospital room"
      "characters": [string]      // role labels shown on screen, e.g. "MOTHER"
    }
  ]
}
Rules:
- Use 6 to 10 beats. Open with a hook that puts the viewer in the situation ("You...").
- Each narration is at most 18 words, plain and concrete. No filler like "imagine" or "ultimately".
- Only state facts you are sure of. If something is uncertain or impossible, say so plainly.
  Do not invent statistics, and do not contradict an earlier beat.
- Keep "emphasis" words identical to words in that beat's narration."""


class ScriptError(ValueError):
    """Raised when the model output is not a valid script."""


@dataclass(frozen=True)
class Beat:
    narration: str
    emphasis: list[str]
    setting: str
    characters: list[str]


@dataclass(frozen=True)
class Script:
    title: str
    beats: list[Beat]


def _extract_json(text: str) -> dict:
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ScriptError("Model output contained no JSON object")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as error:
        raise ScriptError(f"Model output was not valid JSON: {error}") from error


def parse_script(text: str) -> Script:
    data = _extract_json(text)
    title = data.get("title")
    raw_beats = data.get("beats")
    if not isinstance(title, str) or not title.strip():
        raise ScriptError("Script is missing a title")
    if not isinstance(raw_beats, list) or not raw_beats:
        raise ScriptError("Script has no beats")

    beats: list[Beat] = []
    for index, raw in enumerate(raw_beats, start=1):
        if not isinstance(raw, dict):
            raise ScriptError(f"Beat {index} is not an object")
        narration = raw.get("narration")
        setting = raw.get("setting")
        emphasis = raw.get("emphasis", [])
        characters = raw.get("characters", [])
        if not isinstance(narration, str) or not narration.strip():
            raise ScriptError(f"Beat {index} has no narration")
        if not isinstance(setting, str) or not setting.strip():
            raise ScriptError(f"Beat {index} has no setting")
        if not all(isinstance(x, str) for x in emphasis) or not all(
            isinstance(x, str) for x in characters
        ):
            raise ScriptError(f"Beat {index} has non-string emphasis or characters")
        spoken = narration.lower()
        for word in emphasis:
            if word.strip().lower() not in spoken:
                raise ScriptError(
                    f"Beat {index} emphasis {word!r} does not appear in its narration"
                )
        beats.append(Beat(narration.strip(), emphasis, setting.strip(), characters))
    return Script(title.strip(), beats)


def generate_script(settings: Settings, topic: str, retries: int = 2) -> Script:
    messages = [
        llm.Message("system", SYSTEM_PROMPT),
        llm.Message("user", f"Write the script for: What if {topic}?"),
    ]
    last_error: Exception | None = None
    for _ in range(retries + 1):
        try:
            return parse_script(llm.run_model(settings, messages))
        except ScriptError as error:
            last_error = error
    raise ScriptError(f"No valid script after {retries + 1} attempts: {last_error}")
