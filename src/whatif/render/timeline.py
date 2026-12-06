"""Per-beat timing for the animator: when each beat runs, who is speaking when,
and which caption chunk is on screen at each moment.

Times come from narration.timestamps.json (real segment offsets and Cartesia
word timestamps). Without it, durations are estimated from word counts and
words are spaced evenly; the video still renders, just less tightly synced.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from whatif.render import shots as shotlib
from whatif.render.spec import SceneSpec

MAX_CHUNK_WORDS = 6
MAX_CHUNK_CHARS = 36
CHUNK_TAIL = 0.25  # seconds a caption lingers after its last word
SPEAKERS = {"girl_1", "girl_2", "girl_3", "boy_1", "boy_2"}
_END_PUNCT = (".", "!", "?", ";", ":", ",")


@dataclass(frozen=True)
class Caption:
    text: str
    highlight: str
    start: float  # seconds from the start of the beat
    end: float


@dataclass(frozen=True)
class Talk:
    name: str  # character name (upper case) that is speaking
    start: float
    end: float
    text: str = ""  # what they say, shown in a speech bubble


@dataclass
class BeatPlan:
    index: int
    start: float
    duration: float
    scene: SceneSpec
    captions: list[Caption] = field(default_factory=list)
    talks: list[Talk] = field(default_factory=list)
    # Names on screen in the previous beat of the same place; they do not walk in again.
    present_before: frozenset[str] = frozenset()
    shots: list[shotlib.Shot] = field(default_factory=list)
    announce: float | None = None  # seconds the narrator spends reading the title / chapter heading

    def speaking(self, name: str | None, t: float) -> bool:
        return bool(name) and any(k.name == name and k.start <= t < k.end for k in self.talks)

    def talk_at(self, name: str | None, t: float) -> "Talk | None":
        for k in self.talks:
            if k.name == name and k.start <= t < k.end:
                return k
        return None

    def caption_at(self, t: float) -> Caption | None:
        for caption in self.captions:
            if caption.start <= t < caption.end:
                return caption
        return None


def _flatten_words(segment: dict[str, Any], duration: float) -> list[tuple[str, float, float]]:
    """(word, start, end) relative to the segment start, from Cartesia timestamps."""
    words: list[tuple[str, float, float]] = []
    for event in segment.get("word_timestamps") or []:
        if not isinstance(event, dict):
            continue
        for word, start, end in zip(event.get("words") or [], event.get("start") or [], event.get("end") or []):
            try:
                words.append((str(word), float(start), float(end)))
            except (TypeError, ValueError):
                continue
    text_words = str(segment.get("text", "")).split()
    ordered = sorted(words, key=lambda w: w[1])
    # Timestamps must be usable: same word count as the text and inside the clip.
    if (len(ordered) != len(text_words) or not ordered or ordered[-1][2] > duration + 0.5
            or any(b[1] < a[1] for a, b in zip(ordered, ordered[1:]))):
        step = duration / max(1, len(text_words))
        return [(w, i * step, (i + 1) * step) for i, w in enumerate(text_words)]
    # Use the transcript's own spelling and punctuation for display.
    return [(text_words[i], w[1], w[2]) for i, w in enumerate(ordered)]


def _norm(word: str) -> str:
    return re.sub(r"[^\w']+", "", word.lower())


def _chunks(words: list[tuple[str, float, float]], emphasis: list[str], offset: float) -> list[Caption]:
    caps: list[Caption] = []
    group: list[tuple[str, float, float]] = []

    def flush() -> None:
        if not group:
            return
        text = " ".join(w for w, _, _ in group)
        spoken = {_norm(w) for w in text.split()}
        hit = ""
        for phrase in emphasis:
            tokens = [_norm(p) for p in phrase.split()]
            if tokens and all(tok in spoken for tok in tokens):
                hit = phrase
                break
        caps.append(Caption(text, hit, offset + group[0][1], offset + group[-1][2] + CHUNK_TAIL))
        group.clear()

    for item in words:
        group.append(item)
        chars = len(" ".join(w for w, _, _ in group))
        if len(group) >= MAX_CHUNK_WORDS or chars >= MAX_CHUNK_CHARS or (
                item[0].endswith(_END_PUNCT) and len(group) >= 3):
            flush()
    flush()
    # A caption ends when the next one begins, never overlapping it.
    return [Caption(c.text, c.highlight, c.start, min(c.end, caps[i + 1].start) if i + 1 < len(caps) else c.end)
            for i, c in enumerate(caps)]


def _estimate_segments(beats: list[dict], total: float) -> list[dict]:
    """Fallback segment list with durations spread by word count."""
    pieces: list[dict] = []
    for number, beat in enumerate(beats, start=1):
        pieces.append({"beat": number, "kind": "narration", "speaker": "narrator", "text": str(beat.get("narration", ""))})
        for line in beat.get("dialogue") or []:
            if isinstance(line, dict):
                pieces.append({"beat": number, "kind": "dialogue", "speaker": line.get("speaker"), "text": str(line.get("text", ""))})
    weights = [max(1, len(p["text"].split())) for p in pieces]
    clock = 0.0
    for piece, weight in zip(pieces, weights):
        piece["start"], piece["duration"] = clock, total * weight / sum(weights)
        clock += piece["duration"]
    return pieces


def _trim_overlaps(captions: list[Caption]) -> list[Caption]:
    """Each caption ends when the next begins, even across audio segments."""
    return [Caption(c.text, c.highlight, c.start, min(c.end, captions[i + 1].start) if i + 1 < len(captions) else c.end)
            for i, c in enumerate(captions)]


def build_plans(
    beats: list[dict],
    scenes: list[SceneSpec],
    segments: list[dict] | None,
    total: float,
    speaker_names: dict[str, str] | None = None,
) -> list[BeatPlan]:
    """One BeatPlan per beat. `segments` is narration.timestamps.json['segments'] (or None)."""
    if len(scenes) != len(beats):
        raise ValueError(f"{len(scenes)} scenes for {len(beats)} beats")
    segs = segments or _estimate_segments(beats, total)
    names = {k: v.upper() for k, v in (speaker_names or {}).items()}
    by_beat: dict[int, list[dict]] = {}
    for seg in segs:
        by_beat.setdefault(int(seg["beat"]), []).append(seg)
    plans: list[BeatPlan] = []
    previous: frozenset[str] = frozenset()
    previous_setting = ""
    for number, (beat, scene) in enumerate(zip(beats, scenes), start=1):
        group = by_beat.get(number)
        if not group:
            raise ValueError(f"No audio segment for beat {number}")
        start = min(float(s["start"]) for s in group)
        end = max(float(s["start"]) + float(s["duration"]) for s in group)
        emphasis = [e for e in beat.get("emphasis") or [] if isinstance(e, str)]
        plan = BeatPlan(number - 1, start, end - start, scene,
                        present_before=previous if scene.setting == previous_setting else frozenset())
        for seg in group:
            offset = float(seg["start"]) - start
            duration = float(seg["duration"])
            is_dialogue = seg.get("kind") == "dialogue"
            if seg.get("kind") == "announcement":  # spoken over the card, which replaces the caption
                plan.announce = duration
                continue
            speaker = seg.get("speaker") if is_dialogue and seg.get("speaker") in SPEAKERS else None
            who = names.get(speaker, speaker.upper()) if speaker else None
            on_screen = who in {c.name for c in scene.characters if c.name}
            if not (who and on_screen):  # a spoken line shows in the speaker's bubble instead of the caption
                plan.captions += _chunks(_flatten_words(seg, duration), [] if is_dialogue else emphasis, offset)
            if who:
                plan.talks.append(Talk(who, offset, offset + duration, str(seg.get("text", "")).strip()))
        plan.captions.sort(key=lambda c: c.start)
        plan.captions = _trim_overlaps(plan.captions)
        index_of = {c.name: i for i, c in enumerate(scene.characters) if c.name}
        talks = [(index_of[k.name], k.start, k.end) for k in plan.talks if k.name in index_of]
        plan.shots = shotlib.plan_shots(plan.duration, [c.start for c in plan.captions], talks, len(scene.characters))
        plans.append(plan)
        previous = frozenset(c.name for c in scene.characters if c.name)
        previous_setting = scene.setting
    return plans
