"""Turns a "what if" topic into a long-form script of validated beats.

Two passes: an outline of chapters, then each chapter expanded into beats
with the outline and the preceding lines as context. Length is checked
against a target duration.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
import dataclasses
from dataclasses import dataclass, field

from whatif import llm
from whatif.config import Settings
from whatif import research

# Estimated narration pace used to turn minutes into a word target. The real
# duration is only known after TTS; treat this as a planning figure.
WORDS_PER_MINUTE = 150
MIN_MINUTES = 1.0
MAX_BEAT_WORDS = 32
CHAPTER_MIN_RATIO = 0.7
TOTAL_MIN_RATIO = 0.9

OUTLINE_PROMPT = """You plan long-form animated "what if" explainer videos.
Given a topic and a number of chapters, return ONLY a JSON object, no prose and
no code fences:
{
  "title": string,
  "grounded": boolean,   // true only if the premise touches real-world science,
                         // history or events that research can check; false for
                         // fictional, magical, emotional, absurd or personal premises
  "chapters": [
    {"heading": string, "summary": string}  // summary: 2-3 sentences of the
                                            // concrete facts this chapter covers
  ]
}
Rules:
- Chapter 1 opens inside the scenario with a concrete event, not a generic
  introduction or a definition.
- Build one connected progression: immediate experience, practical consequences,
  wider effects, conflicts/trade-offs, and a meaningful long-term outcome.
- Give every chapter a distinct narrative job. Do not revisit a mechanic or
  consequence just to fill space.
- Make chapter headings specific and intriguing without clickbait.
- Summaries must identify concrete developments. For grounded premises, include
  factual questions that can be researched. Avoid vague topics such as "society changes".
- Any premise is welcome, including silly, emotional or impossible ones. Take the
  rule of the premise literally and follow its logic to unexpected places.
- Make it entertaining, not a lecture. Every chapter needs a twist: an ironic
  side effect, a loophole, a reversal or an absurd-but-logical escalation. Plant
  one running gag or recurring object in chapter 1 and pay it off later. The
  last chapter lands a real punchline or an emotionally true ending.
- Separate the hypothetical premise from real-world facts. Never present an
  imagined outcome as established evidence.
- Do not invent real-world statistics. For grounded premises, say so when
  something is impossible or uncertain."""

CHAPTER_PROMPT = """You are the lead writer of a polished, story-driven
documentary about a "what if" scenario. Write for an intelligent general
audience. The narration must sound like a human documentary narrator, not an
AI summary, school essay, wiki entry, or list of facts.

Characters are simple round-headed stick figures. Each beat is one short,
visually clear scene. The narration carries the story; character dialogue adds
personality and reactions without repeating the narration.

Return ONLY a JSON object, no prose and no code fences:
{
  "beats": [
    {
      "narration": string,        // natural spoken narration
      "emphasis": [string],       // 1-2 words copied EXACTLY from this narration
      "setting": string,          // specific, drawable location
      "characters": [string],     // visible character labels
      "dialogue": [{"speaker": "girl_1|girl_2|girl_3|boy_1|boy_2", "text": string}]
    }
  ]
}
STORY AND NARRATION RULES:
- Write a continuous story, not a sequence of disconnected explanations.
  Each beat must follow naturally from the previous one with clear cause,
  consequence, escalation, discovery, or a change in the situation.
- Keep the viewer inside the scenario. Prefer concrete second-person present
  tense ("You step outside...") when it fits. Explain science and context
  through what the viewer experiences, notices, tries, or has to deal with.
- Every beat must add a NEW development, useful fact, consequence, decision,
  obstacle, or visual reveal. Do not restate an earlier point in different words.
- Use specific, imaginable details instead of abstract filler. Make scenes easy
  to picture and animate. A setting must be a real drawable place, not a vague
  concept such as "lab concept" or "society".
- Use natural spoken English with varied sentence openings and rhythm. Write
  like a skilled documentary voice-over: clear, confident, curious, and
  occasionally witty where appropriate, never forced or melodramatic.
- Avoid AI-sounding phrases and empty transitions, including "your mind now
  hosts", "ultimately", "this changes everything", "little do you know",
  "imagine", "in a world where", and repeated "you realize" constructions.
- Avoid textbook phrasing such as "this is because", "thus", "therefore", or
  "such [thing]" when a direct, conversational sentence would be clearer.
- Do not explain the same mechanic more than once. Once the audience
  understands a rule, move to its next consequence.
- Do not use fake precision, invented statistics, fabricated quotes, or
  unsupported claims about what "scientists", "experts", "courts", or "people"
  would do. Label projections and speculation clearly.
- Keep the scenario's rules consistent. If the premise grants a power, define
  its limits only when the story needs them; do not silently add new powers.
- Each narration is one to three spoken sentences, at most %d words. Vary
  sentence length; do not force every beat into the same template.
- Cover the chapter summary in a logical sequence and aim for the requested
  word count with meaningful developments, not padding.

HUMOR AND TWISTS:
- The video must be fun to watch. Find the comedy in the premise: take its rule
  literally, escalate it, and show the awkward, petty or ironic ways real people
  would deal with it. Use dry understatement, specific absurd details, and
  callbacks to earlier jokes and the running gag.
- Give the chapter at least one genuine twist (a reversal, a loophole, a bad
  side effect of a good thing) and land it on the final words of a beat.
- Mix tones: a funny chapter can still end on something true or touching. When a
  premise is emotional, let humor and warmth carry it rather than gloom.
- Jokes must come from the situation, never from forced puns, meme phrases or
  "plot twist!" announcements. Never mock real groups of people.

@@RULES@@
DIALOGUE:
- Dialogue is REQUIRED in at least two different beats in every chapter.
- Use 1-2 concise lines per dialogue beat. Dialogue should sound like
  spontaneous conversation: a question, disagreement, joke, concern, or
  practical observation that a real person might say in that moment.
- Dialogue must add a reaction or perspective that narration does not already
  provide. Never paraphrase or repeat the narrator's sentence.
- Each dialogue item has speaker exactly one of "girl_1", "girl_2", "girl_3",
  "boy_1", or "boy_2", plus a concise natural spoken line in text.
- Each speaker ID represents one recurring character voice. Keep the same
  speaker ID for the same character throughout the entire video; do not
  randomly switch a character's voice.
- Use different speaker IDs for distinct characters when the scene calls for
  them. Do not add a character solely to force dialogue into a scene; use the
  recurring on-screen host/observer when appropriate.
- The character labels in "characters" must include the speakers who appear
  in that beat.

CONTINUITY:
- Never contradict the outline, the scenario rules, or earlier chapters.
- Do not repeat points made in earlier chapters. Treat the last lines already
  written as continuity context, not as text to imitate.
- Do not wrap up the entire video unless this is the final chapter.
""" % MAX_BEAT_WORDS



class ScriptError(ValueError):
    """Raised when model output is not a valid or sufficiently long script."""


@dataclass(frozen=True)
class Beat:
    narration: str
    emphasis: list[str]
    setting: str
    characters: list[str]
    dialogue: list[dict[str, str]] = field(default_factory=list)
    chapter: str | None = None  # heading of the chapter this beat opens, else None


@dataclass(frozen=True)
class Script:
    title: str
    beats: list[Beat]
    sources: list[dict[str, str]] = field(default_factory=list)
    format: str = "long"  # "short" for a one-pass comedy short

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
            if speaker not in {"girl_1", "girl_2", "girl_3", "boy_1", "boy_2"}:
                raise ScriptError(f"Beat {index} dialogue line {line_no} speaker must be girl_1, girl_2, girl_3, boy_1, or boy_2")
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


def _ask(settings: Settings, system: str, user: str, parse, retries: int = 1):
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
    retries: int = 1,
    log: Callable[[str], None] | None = None,
    checkpoint: Callable[[Script], None] | None = None,
) -> Script:
    if minutes < MIN_MINUTES:
        raise ScriptError(f"minutes must be at least {MIN_MINUTES:g}")
    say = log or (lambda _message: None)
    target_words = int(minutes * WORDS_PER_MINUTE)
    chapter_count = max(4, round(minutes * 1.2))

    say(f"Planning outline ({chapter_count} chapters, ~{target_words} words)")
    grounded = True

    def parse_planned(text: str):
        nonlocal grounded
        outline = parse_outline(text)
        flag = _extract_json(text).get("grounded")
        grounded = flag if isinstance(flag, bool) else True  # unknown: assume real-world and research it
        return outline

    title, chapters = _ask(
        settings,
        OUTLINE_PROMPT,
        f"Topic: What if {topic}?\nWrite exactly {chapter_count} chapters.",
        parse_planned,
        retries,
    )
    if grounded and not settings.tavily_api_key:
        say("No TAVILY_API_KEY: writing without research")
        grounded = False
    say("Premise is grounded in real-world facts: researching" if grounded else "Premise is imaginative: writing without research")
    say(f"Outline ready: {len(chapters)} chapters, target {target_words} words")
    outline_text = "\n".join(
        f"{i}. {c['heading']}: {c['summary']}" for i, c in enumerate(chapters, 1)
    )
    chapter_words = target_words // len(chapters)
    minimum = int(chapter_words * CHAPTER_MIN_RATIO)

    def parse_chapter(text: str) -> list[Beat]:
        beats = parse_beats(_extract_json(text).get("beats"))
        dialogue_beats = sum(bool(beat.dialogue) for beat in beats)
        if dialogue_beats < 2:
            raise ScriptError(
                f"Chapter has dialogue in {dialogue_beats} beats; at least 2 different beats must contain character dialogue"
            )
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
        sources: list[research.Source] = []
        chapter_grounded = grounded
        if grounded:
            say(f"Researching chapter {number}/{len(chapters)}: {chapter['heading']}")
            try:
                sources = research.search(settings, f"{topic}: {chapter['heading']}. {chapter['summary']} Prioritize scientific reviews, government health agencies, universities, and primary research.")
            except research.ResearchError as error:
                say(f"Research unavailable ({error}); writing this chapter without sources")
                chapter_grounded = False
        source_text = research.format_sources(sources) if sources else ""
        all_sources.extend({"title": source.title, "url": source.url} for source in sources)
        say(f"Found {len(sources)} sources; drafting chapter" if sources else f"Drafting chapter {number}/{len(chapters)}")
        previous = "\n".join(b.narration for b in all_beats[-3:]) or "(start of video)"
        user = (
            f"Video: What if {topic}?\n\nFull outline:\n{outline_text}\n\n"
            f"Last lines already written:\n{previous}\n\n"
            f"Write chapter {number} of {len(chapters)}: {chapter['heading']}.\n"
            f"Summary: {chapter['summary']}\n\n"
            + (f"Research sources (use only supported claims; URLs are source references):\n{source_text}\n\n" if chapter_grounded else "")
            + f"Target: about {chapter_words} words of narration in total.\n"
            f"Hard minimum: {minimum} narration words. Do not stop early; add "
            "additional distinct beats until the chapter reaches the target. "
            "Never pad with repetition."
        )
        chapter_beats = _ask(settings, chapter_prompt(chapter_grounded), user, parse_chapter, retries)
        if chapter_beats:  # the first beat carries the chapter heading, for the on-screen chapter card
            chapter_beats[0] = dataclasses.replace(chapter_beats[0], chapter=chapter["heading"])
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


GROUNDED_RULES = """FACTUAL INTEGRITY:
- Use supplied research as the factual basis for real-world claims.
- Distinguish demonstrated human evidence from animal studies, proposals,
  simulations, and theoretical possibilities.
- Preserve uncertainty and disagreement. Never turn correlation into
  causation or a possibility into a certainty.
- The hypothetical premise may be fictional, but clearly separate it from
  real-world science. Do not claim that speculative technology exists.
- Before returning JSON, audit every factual sentence against the supplied
  sources. Remove unsupported details, invented examples presented as facts,
  and claims stronger than the evidence. Return only the final chapter JSON."""

SPECULATIVE_RULES = """FICTIONAL PREMISE (no research supplied):
- This premise is imaginative, personal or impossible. Build it from the rules the
  premise states and from everyday human behavior; there are no sources to follow.
- Define the premise's limits only as the story needs. Keep them consistent.
- You may use well-known general facts, but never invent statistics, studies,
  quotes or named experts, and do not claim that anything fictional exists in
  the real world. Keep real-world claims modest and clearly hedged."""


def chapter_prompt(grounded: bool) -> str:
    return CHAPTER_PROMPT.replace("@@RULES@@", GROUNDED_RULES if grounded else SPECULATIVE_RULES)


SHORT_PROMPT = """You are a comedy writer for viral short videos (30 to 60 seconds).
The video is animated: simple round-headed stick figures acting out a funny "what if".
The goal is to make the viewer laugh out loud and want to share it. Facts are
optional; jokes are not.

Return ONLY a JSON object, no prose and no code fences:
{
  "title": string,           // a funny, specific title (under 70 characters)
  "beats": [
    {
      "narration": string,   // what the deadpan narrator says
      "emphasis": [string],  // 1-2 words copied EXACTLY from this narration
      "setting": string,     // specific, drawable location
      "characters": [string],
      "dialogue": [{"speaker": "girl_1|girl_2|girl_3|boy_1|boy_2", "text": string}]
    }
  ]
}

COMEDY CRAFT:
- Open on the premise inside the first sentence. No intro, no "imagine", no
  throat clearing. The first beat is already funny or intriguing.
- Take the premise literally and escalate it: each beat is a bigger, dumber or
  more petty consequence than the one before. Use the rule of three: set up a
  pattern twice, break it the third time.
- Jokes come from specific, visual, absurd details and from how ordinary people
  would react: deadpan understatement, wrong priorities, over-reactions, loopholes.
- The narrator is dry and calm while the situation gets crazier. Characters react
  with short, human lines: panic, denial, bargaining, petty arguments.
- Plant a running gag or object in the first third and bring it back twice. The
  last beat is the best joke or a sharp twist, and it must land on its final
  words. End there: no moral, no recap, no "and that's what would happen".
- Keep everything drawable: each beat is one clear visual moment with named
  objects (a duck, money, balloons, a clown, a rocket, pizza, a dog) and a place.
- Never explain a joke. Never use meme phrases, "plot twist", or forced puns.
  Never mock real groups of people. Keep it clean and good-natured.

FORMAT RULES:
- %(beats)s beats, about %(words)d narration words in total. Each narration is one
  or two short spoken sentences, at most %(maxwords)d words.
- At least 4 different beats contain dialogue (1 or 2 punchy lines, under 12 words
  each). Dialogue must add a reaction or a joke the narration does not already say.
- speaker is exactly one of girl_1, girl_2, girl_3, boy_1, boy_2. Keep one ID per
  character, and list every speaker in that beat's "characters".
- Vary the settings: at least three different places for a 12-beat short.
"""

SHORT_MAX_BEAT_WORDS = 20
SHORT_WORDS_PER_SECOND = 2.6


def generate_short(
    settings: Settings,
    topic: str,
    seconds: float = 45.0,
    retries: int = 2,
    log: Callable[[str], None] | None = None,
) -> Script:
    """A 20-90 second comedy short written in a single pass: no research, no chapters."""
    if not 20 <= seconds <= 90:
        raise ScriptError("seconds must be between 20 and 90 for a short")
    say = log or (lambda _message: None)
    words = int(seconds * SHORT_WORDS_PER_SECOND)
    beat_count = max(8, round(words / 11))
    prompt = SHORT_PROMPT % {"beats": beat_count, "words": words, "maxwords": SHORT_MAX_BEAT_WORDS}
    minimum = int(words * 0.7)
    title = ""

    def parse_short(text: str) -> list[Beat]:
        nonlocal title
        data = _extract_json(text)
        beats = parse_beats(data.get("beats"))
        too_long = [i for i, b in enumerate(beats, 1) if len(b.narration.split()) > SHORT_MAX_BEAT_WORDS]
        if too_long:
            raise ScriptError(f"Beats {too_long} are longer than {SHORT_MAX_BEAT_WORDS} words; keep each short and punchy")
        if sum(bool(b.dialogue) for b in beats) < 4:
            raise ScriptError("At least 4 different beats must contain character dialogue")
        total = sum(len(b.narration.split()) for b in beats)
        if total < minimum:
            raise ScriptError(f"Only {total} narration words; need about {words}. Add more escalating beats")
        if len({b.setting.strip().lower() for b in beats}) < 3:
            raise ScriptError("Use at least three different places")
        heading = data.get("title")
        title = " ".join(heading.split())[:90] if isinstance(heading, str) and heading.strip() else f"What if {topic}?"
        return beats

    say(f"Writing a ~{int(seconds)}-second comedy short ({beat_count} beats)")
    beats = _ask(settings, prompt, f"Premise: What if {topic}?", parse_short, retries)
    say(f"Short ready: {len(beats)} beats, {sum(len(b.narration.split()) for b in beats)} words")
    return Script(title, beats, [], "short")
