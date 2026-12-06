"""Shot planning: cut each beat into short shots with varied framing.

Long single shots feel like a slideshow. Real explainers cut every few seconds
and change the framing (wide, medium, face close-up, feet). Cuts are placed on
caption boundaries when one is close, so they land on the narration.
"""

from __future__ import annotations

from dataclasses import dataclass

TARGET_SHOT = 3.0      # seconds
MIN_SHOT = 1.6
SNAP_WINDOW = 0.8      # how far a cut may move to land on a new caption
FIRST_SHOT_MIN = 2.0   # long enough for new arrivals to finish walking in

WIDE, MEDIUM, CLOSEUP, FEET = "wide", "medium", "closeup", "feet"
_ROTATION = (MEDIUM, WIDE, MEDIUM, FEET, WIDE, MEDIUM, CLOSEUP, WIDE)


@dataclass(frozen=True)
class Shot:
    start: float  # seconds from the start of the beat
    end: float
    framing: str
    target: int | None  # index into scene.characters; None for wide shots


def cut_times(duration: float, caption_starts: list[float]) -> list[float]:
    """Interior cut points, roughly TARGET_SHOT apart, snapped to caption starts."""
    count = max(1, round(duration / TARGET_SHOT))
    cuts: list[float] = []
    for k in range(1, count):
        ideal = duration * k / count
        near = [c for c in caption_starts if abs(c - ideal) <= SNAP_WINDOW]
        cut = min(near, key=lambda c: abs(c - ideal)) if near else ideal
        floor = max(FIRST_SHOT_MIN if not cuts else cuts[-1] + MIN_SHOT, MIN_SHOT)
        if cut >= floor and duration - cut >= MIN_SHOT:
            cuts.append(cut)
    return cuts


def plan_shots(duration: float, caption_starts: list[float], talks: list[tuple[int, float, float]],
               character_count: int) -> list[Shot]:
    """`talks` holds (character index, start, end) for each spoken dialogue line."""
    edges = [0.0, *cut_times(duration, caption_starts), duration]
    shots: list[Shot] = []
    rotation = 0
    for i, (start, end) in enumerate(zip(edges, edges[1:])):
        if i == 0 or character_count == 0:
            framing, target = WIDE, None
        else:
            speaker = _speaker(talks, start, end)
            if speaker is not None:
                # Someone is talking: cover them, mostly medium so the scene stays visible, with an occasional close-up.
                framing = CLOSEUP if shots[-1].framing == MEDIUM and shots[-1].target == speaker else MEDIUM
                target = speaker
            else:
                framing = _ROTATION[rotation % len(_ROTATION)]
                rotation += 1
                target = None if framing == WIDE else (i + rotation) % character_count
            if framing == shots[-1].framing and target == shots[-1].target:
                framing, target = (WIDE, None) if framing != WIDE else (MEDIUM, i % character_count)
        shots.append(Shot(start, end, framing, target))
    return shots


def _speaker(talks: list[tuple[int, float, float]], start: float, end: float) -> int | None:
    best, best_overlap = None, 0.0
    for index, t0, t1 in talks:
        overlap = min(end, t1) - max(start, t0)
        if overlap > best_overlap:
            best, best_overlap = index, overlap
    return best if best_overlap >= 0.5 * (end - start) else None


def shot_at(shots: list[Shot], t: float) -> Shot:
    for shot in shots:
        if shot.start <= t < shot.end:
            return shot
    return shots[-1] if t >= shots[-1].end else shots[0]
