"""Turns a "what if" topic into a long-form script of validated beats.

Two passes: an outline of chapters, then each chapter expanded into beats
with the outline and the preceding lines as context. Length is checked
against a target duration.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from whatif import llm
from whatif.config import Settings
from whatif import research

# Estimated narration pace used to turn minutes into a word target. The real
# duration is only known after TTS; treat this as a planning figure.
WORDS_PER_MINUTE = 150
MIN_MINUTES = 1.0
MAX_BEAT_WORDS = 24
CHAPTER_MIN_RATIO = 0.8
TOTAL_MIN_RATIO = 0.9

OUTLINE_PROMPT = """You plan long-form animated "what if" explainer videos.
Given a topic and a number of chapters, return ONLY a JSON object, no prose and
no code fences:
{
  "title": string,
  "chapters": [
    {"heading": string, "summary": string}  // summary: 2-3 sentences of the
                                            // concrete facts this chapter covers
  ]
}
Rules:
- Chapter 1 hooks the viewer by putting them in the situation ("You...").
- Chapters build on each other: what happens first, then consequences over time,
  then the long-term picture. No two chapters cover the same ground.
- Only include facts you are sure of. If something is impossible or uncertain,
  the chapter should say so plainly. Do not invent statistics."""

CHAPTER_PROMPT = """You write one chapter of a long-form animated "what if" video.
Characters are simple round-headed stick figures. Each beat is one short scene.

Return ONLY a JSON object, no prose and no code fences:
{
  "beats": [
    {
      "narration": string,        // spoken line
      "emphasis": [string],       // 1-2 words copied EXACTLY from this narration
      "setting": string,          // where the scene happens, e.g. "hospital room"
      "characters": [string],     // visible character labels, e.g. "MOTHER"
      "dialogue": [{"speaker": "girl|boy", "text": string}] // optional spoken lines
    }
  ]
}
Rules:
- Cover everything in the chapter summary, in order, in the requested word count.
- Each narration is one or two plain, concrete sentences, at most %d words.
- Use supplied research as the factual basis. Do not invent statistics, outcomes, quotations, or details.
- Distinguish demonstrated human evidence from animal studies, proposals, and theoretical possibilities.
- Preserve uncertainty and disagreement; never turn correlation into causation or mixed evidence into proof.
- Dialogue is optional; include it only when a character is visibly speaking or a short exchange improves the scene.
- Each dialogue item has speaker exactly "girl" or "boy" and a concise natural spoken line in text.
- The speaker value selects the voice, not the character's name. Use girl for a female character voice and boy for a male character voice.
- Keep dialogue concise, distinct from narration, and consistent with the scene. Do not force dialogue into every beat.
- Never contradict the outline or earlier lines.
- Do not repeat points made in earlier chapters. No filler such as "imagine" or
  "ultimately"; do not wrap up the video unless this is the final chapter.""" % MAX_BEAT_WORDS


REVIEW_PROMPT = """You are a rigorous fact-checking editor for a science and health explainer.
Compare every factual claim with the supplied research. Flag false, contradicted, unsupported,
overconfident, misleading, or internally contradictory claims. Pay special attention to human
versus animal evidence, what has actually been demonstrated in humans, causal claims, statistics,
and invented examples. Return ONLY JSON:
{"issues":[{"quote":"exact claim","problem":"why it is unsafe or unsupported","severity":"high|medium"}]}
If there are no material issues, return {"issues":[]}."""


class ScriptError(ValueError):
    """Raised when model output is not a valid or sufficiently long script."""


@dataclass(frozen=True)
class Beat:
    narration: str
    emphasis: list[str]
    setting: str
    characters: list[str]
    dialogue: list[dict[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class Script:
    title: str
    beats: list[Beat]
    sources: list[dict[str, str]] = field(default_factory=list)

    @property
    def word_count(self) -> int:
        return sum(len(b.narration.split()) for b in self.beats)

    @property
    def estimated_minutes(self) -> float:
        return self.word_count / WORDS_PER_MINUTE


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


def _normalize(text: str) -> str:
    """Lowercase and strip punctuation so phrases compare by their words."""
    return " ".join(re.sub(r"[^\w']+", " ", text.lower()).split())


def parse_beats(raw_beats: object) -> list[Beat]:
    if not isinstance(raw_beats, list) or not raw_beats:
        raise ScriptError("Chapter has no beats")
    beats: list[Beat] = []
    for index, raw in enumerate(raw_beats, start=1):
        if not isinstance(raw, dict):
            raise ScriptError(f"Beat {index} is not an object")
        narration = raw.get("narration")
        setting = raw.get("setting")
        emphasis = raw.get("emphasis", [])
        characters = raw.get("characters", [])
        dialogue = raw.get("dialogue", [])
        if not isinstance(narration, str) or not narration.strip():
            raise ScriptError(f"Beat {index} has no narration")
        if not isinstance(setting, str) or not setting.strip():
            raise ScriptError(f"Beat {index} has no setting")
        if not isinstance(emphasis, list) or not isinstance(characters, list):
            raise ScriptError(f"Beat {index} emphasis and characters must be lists")
        if not isinstance(dialogue, list):
            raise ScriptError(f"Beat {index} dialogue must be a list")
        clean_dialogue: list[dict[str, str]] = []
        for line_no, line in enumerate(dialogue, start=1):
            if not isinstance(line, dict):
                raise ScriptError(f"Beat {index} dialogue line {line_no} must be an object")
            speaker, spoken_text = line.get("speaker"), line.get("text")
            if speaker not in {"girl", "boy"}:
                raise ScriptError(f"Beat {index} dialogue line {line_no} speaker must be 'girl' or 'boy'")
            if not isinstance(spoken_text, str) or not spoken_text.strip():
                raise ScriptError(f"Beat {index} dialogue line {line_no} needs non-empty text")
            if len(spoken_text.split()) > 35:
                raise ScriptError(f"Beat {index} dialogue line {line_no} is too long (max 35 words)")
            clean_dialogue.append({"speaker": speaker, "text": spoken_text.strip()})
        if not all(isinstance(x, str) for x in emphasis + characters):
            raise ScriptError(f"Beat {index} has non-string emphasis or characters")
        if len(narration.split()) > MAX_BEAT_WORDS:
            raise ScriptError(
                f"Beat {index} narration is longer than {MAX_BEAT_WORDS} words"
            )
        # Emphasis only picks which words get highlighted in captions. A phrase the
        # model got slightly wrong is dropped rather than failing the whole script.
        spoken = f" {_normalize(narration)} "
        kept = [
            word.strip()
            for word in emphasis
            if _normalize(word) and f" {_normalize(word)} " in spoken
        ]
        beats.append(Beat(narration.strip(), kept, setting.strip(), characters, clean_dialogue))
    return beats


def parse_outline(text: str) -> tuple[str, list[dict[str, str]]]:
    data = _extract_json(text)
    title = data.get("title")
    raw = data.get("chapters")
    if not isinstance(title, str) or not title.strip():
        raise ScriptError("Outline is missing a title")
    if not isinstance(raw, list) or not raw:
        raise ScriptError("Outline has no chapters")
    chapters: list[dict[str, str]] = []
    for index, item in enumerate(raw, start=1):
        heading = item.get("heading") if isinstance(item, dict) else None
        summary = item.get("summary") if isinstance(item, dict) else None
        if not isinstance(heading, str) or not isinstance(summary, str):
            raise ScriptError(f"Chapter {index} needs a heading and a summary")
        chapters.append({"heading": heading.strip(), "summary": summary.strip()})
    return title.strip(), chapters


def _ask(settings: Settings, system: str, user: str, parse, retries: int = 2):
    """Call the model, re-prompting with the validation error on failure."""
    messages = [llm.Message("system", system), llm.Message("user", user)]
    last_error: ScriptError | None = None
    for _ in range(retries + 1):
        reply = llm.run_model(settings, messages)
        try:
            return parse(reply)
        except ScriptError as error:
            last_error = error
            messages = [
                llm.Message("system", system),
                llm.Message("user", user),
                llm.Message("assistant", reply),
                llm.Message(
                    "user",
                    f"That was rejected: {error}. Return the full corrected JSON only.",
                ),
            ]
    raise ScriptError(f"No valid output after {retries + 1} attempts: {last_error}")


def generate_script(
    settings: Settings,
    topic: str,
    minutes: float = 8.0,
    retries: int = 2,
    log: Callable[[str], None] | None = None,
    checkpoint: Callable[[Script], None] | None = None,
) -> Script:
    if not settings.tavily_api_key:
        raise research.ResearchError("TAVILY_API_KEY is required for researched script generation")
    if minutes < MIN_MINUTES:
        raise ScriptError(f"minutes must be at least {MIN_MINUTES:g}")
    say = log or (lambda _message: None)
    target_words = int(minutes * WORDS_PER_MINUTE)
    chapter_count = max(4, round(minutes * 1.2))

    say(f"Planning outline ({chapter_count} chapters, ~{target_words} words)")
    title, chapters = _ask(
        settings,
        OUTLINE_PROMPT,
        f"Topic: What if {topic}?\nWrite exactly {chapter_count} chapters.",
        parse_outline,
        retries,
    )
    say(f"Outline ready: {len(chapters)} chapters, target {target_words} words")
    outline_text = "\n".join(
        f"{i}. {c['heading']}: {c['summary']}" for i, c in enumerate(chapters, 1)
    )
    chapter_words = target_words // len(chapters)
    minimum = int(chapter_words * CHAPTER_MIN_RATIO)

    def parse_chapter(text: str) -> list[Beat]:
        beats = parse_beats(_extract_json(text).get("beats"))
        words = sum(len(b.narration.split()) for b in beats)
        if words < minimum:
            raise ScriptError(
                f"Chapter has {words} words but needs about {chapter_words}; "
                "add more beats with new concrete detail"
            )
        return beats

    all_beats: list[Beat] = []
    all_sources: list[dict[str, str]] = []
    for number, chapter in enumerate(chapters, start=1):
        say(f"Researching chapter {number}/{len(chapters)}: {chapter['heading']}")
        sources = research.search(settings, f"{topic}: {chapter['heading']}. {chapter['summary']} Prioritize scientific reviews, government health agencies, universities, and primary research.")
        source_text = research.format_sources(sources)
        all_sources.extend({"title": source.title, "url": source.url} for source in sources)
        say(f"Found {len(sources)} sources; drafting chapter")
        previous = "\n".join(b.narration for b in all_beats[-3:]) or "(start of video)"
        user = (
            f"Video: What if {topic}?\n\nFull outline:\n{outline_text}\n\n"
            f"Last lines already written:\n{previous}\n\n"
            f"Write chapter {number} of {len(chapters)}: {chapter['heading']}.\n"
            f"Summary: {chapter['summary']}\n\n"
            f"Research sources (use only supported claims; URLs are source references):\n{source_text}\n\n"
            f"Target: about {chapter_words} words of narration in total."
        )
        chapter_beats = _ask(settings, CHAPTER_PROMPT, user, parse_chapter, retries)
        say(f"Fact-checking chapter {number}/{len(chapters)}")
        review_text = llm.run_model(settings, [
            llm.Message("system", REVIEW_PROMPT),
            llm.Message("user", "Chapter narration:\n" + "\n".join(b.narration for b in chapter_beats) + "\n\nResearch:\n" + source_text),
        ])
        issues = _extract_json(review_text).get("issues")
        if not isinstance(issues, list):
            raise ScriptError(f"Chapter {number} fact-check returned an invalid structure")
        if issues:
            say(f"Reviewer flagged {len(issues)} concern(s); rewriting chapter")
            rewrite_user = user + "\n\nIndependent fact-check findings:\n" + json.dumps(issues, ensure_ascii=False) + "\nRewrite the full chapter. Remove or carefully qualify unsupported claims; do not defend them."
            chapter_beats = _ask(settings, CHAPTER_PROMPT, rewrite_user, parse_chapter, retries)
            final_text = llm.run_model(settings, [
                llm.Message("system", REVIEW_PROMPT),
                llm.Message("user", "Rewritten narration:\n" + "\n".join(b.narration for b in chapter_beats) + "\n\nResearch:\n" + source_text),
            ])
            remaining = _extract_json(final_text).get("issues")
            if not isinstance(remaining, list) or remaining:
                raise ScriptError(f"Chapter {number} still has factual concerns after rewrite; refusing to finish script")
        all_beats.extend(chapter_beats)
        if checkpoint:
            checkpoint(Script(title, list(all_beats), list(all_sources)))
        say(
            f"Chapter {number}/{len(chapters)} done "
            f"({sum(len(b.narration.split()) for b in all_beats)} words so far)"
        )

    script = Script(title, all_beats, all_sources)
    if script.word_count < target_words * TOTAL_MIN_RATIO:
        raise ScriptError(
            f"Script has {script.word_count} words (~{script.estimated_minutes:.1f} min), "
            f"below the {minutes:g}-minute target of {target_words} words"
        )
    return script
