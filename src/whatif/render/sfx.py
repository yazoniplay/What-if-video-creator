"""Sound effects synthesised in code: no samples, so no licensing questions.

`events_for` turns the beat plans into (time, sound) cues; `render_track` mixes
them into a mono 16-bit WAV the length of the narration, which the video step
lays quietly under the voice.
"""

from __future__ import annotations

import math
import random
import wave
from array import array
from collections.abc import Callable, Sequence
from pathlib import Path

from whatif.render import hud

Cue = tuple[float, str]
TAU = math.tau


def _env(i: int, n: int, attack: float, release: float) -> float:
    a, r = max(1, int(n * attack)), max(1, int(n * release))
    return min(1.0, i / a, (n - i) / r)


def whoosh(rate: int, length: float = 0.5, seed: int = 1) -> list[float]:
    """Noise whose brightness sweeps up then down, shaped like a bell."""
    rng, n = random.Random(seed), int(rate * length)
    out, low = [], 0.0
    for i in range(n):
        k = i / n
        alpha = 0.04 + 0.5 * math.sin(math.pi * k) ** 2
        low += alpha * (rng.uniform(-1, 1) - low)
        out.append(low * math.sin(math.pi * k) ** 1.5 * 1.7)
    return out


def pop(rate: int, pitch: float = 620.0) -> list[float]:
    n = int(rate * 0.14)
    return [math.sin(TAU * (pitch * (1 - 0.6 * i / n)) * i / rate) * math.exp(-5.0 * i / n) for i in range(n)]


def ding(rate: int, pitch: float = 1318.5) -> list[float]:
    n = int(rate * 0.7)
    return [(math.sin(TAU * pitch * i / rate) + 0.5 * math.sin(TAU * pitch * 2.0 * i / rate) + 0.25 * math.sin(TAU * pitch * 3.0 * i / rate))
            * math.exp(-5.5 * i / n) * 0.55 for i in range(n)]


def beep(rate: int) -> list[float]:
    n = int(rate * 0.07)
    return [math.copysign(1.0, math.sin(TAU * 1760 * i / rate)) * 0.25 * _env(i, n, 0.05, 0.4) for i in range(n)]


def riser(rate: int) -> list[float]:
    """A short rising shimmer that lands on a pop: the title card."""
    n = int(rate * 0.5)
    sweep = [math.sin(TAU * (300 + 700 * (i / n) ** 2) * i / rate) * 0.35 * (i / n) for i in range(n)]
    return sweep + pop(rate, 880.0)


SOUNDS: dict[str, Callable[[int], list[float]]] = {
    "whoosh": lambda r: whoosh(r, 0.45), "swoosh": lambda r: whoosh(r, 0.7, seed=3), "pop": pop, "ding": ding,
    "beep": beep, "title": riser,
}
GAIN = {"whoosh": 0.35, "swoosh": 0.45, "pop": 0.5, "ding": 0.5, "beep": 0.4, "title": 0.55}


def events_for(plans: Sequence, max_alarm: float = 6.0) -> list[Cue]:
    """Cues for each beat: a whoosh at every scene change, plus sounds for cards, counters, alarms and bubbles."""
    cues: list[Cue] = []
    for i, plan in enumerate(plans):
        scene, start = plan.scene, plan.start
        if i > 0:
            cues.append((start, "whoosh"))
        if scene.title:
            cues.append((start, "title"))
        elif scene.chapter:
            cues.append((start, "swoosh"))
        if scene.counter:
            cues.append((start + 2.1, "ding"))
        if scene.tracker and math.floor(scene.tracker.end) > math.floor(scene.tracker.start):  # a whole unit ticked over
            cues.append((min(start + 0.3 + max(hud.COUNT_SECONDS, plan.duration - 0.6), start + plan.duration - 0.1), "ding"))
        if any(p.name == "alarm_clock" for p in scene.props):
            t = 0.0
            while t < min(plan.duration, max_alarm):
                if (t % 3.0) < 1.8:  # the prop rings 1.8 s of every 3 s
                    cues.append((start + t, "beep"))
                t += 0.2
        for ch in scene.characters:
            if ch.pose in ("think", "shrug", "laugh", "cheer", "cry"):
                cues.append((start + 0.6, "pop"))
                break
    return [c for c in cues if c[0] >= 0]


def render_track(cues: Sequence[Cue], duration: float, out_path: Path, rate: int = 24000) -> Path:
    """Mix the cues into a mono WAV of `duration` seconds."""
    total = int(duration * rate)
    mix = [0.0] * total
    cache: dict[str, list[float]] = {}
    for time, name in cues:
        if name not in SOUNDS:
            continue
        samples = cache.setdefault(name, SOUNDS[name](rate))
        gain, offset = GAIN[name], int(time * rate)
        for j, value in enumerate(samples):
            if offset + j >= total:
                break
            mix[offset + j] += value * gain
    peak = max((abs(v) for v in mix), default=0.0)
    scale = 0.9 / peak if peak > 0.9 else 1.0
    data = array("h", (int(max(-1.0, min(1.0, v * scale)) * 32767) for v in mix))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(data.tobytes())
    return out_path
