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


# ---- comedy sounds ------------------------------------------------------------------------------------------

def _noise(rate: int, length: float, seed: int, bright: float = 1.0) -> list[float]:
    """White noise, optionally dulled (bright < 1) with a one-pole low-pass."""
    rng, n, low, out = random.Random(seed), int(rate * length), 0.0, []
    for _ in range(n):
        low += bright * (rng.uniform(-1, 1) - low)
        out.append(low)
    return out


def _tone(rate: int, length: float, freq: Callable[[float], float], harmonics: Sequence[float] = (1.0,),
          decay: float = 0.0, vibrato: float = 0.0) -> list[float]:
    """A tone whose pitch follows freq(t); `harmonics` are the strengths of the overtones."""
    n, phase, out = int(rate * length), 0.0, []
    for i in range(n):
        t = i / rate
        phase += TAU * freq(t) * (1 + vibrato * math.sin(TAU * 5.5 * t)) / rate
        v = sum(a * math.sin(phase * (h + 1)) for h, a in enumerate(harmonics))
        out.append(v * math.exp(-decay * t) * _env(i, n, 0.03, 0.12))
    return out


def laugh(rate: int) -> list[float]:
    """A small crowd laughing: a run of breathy 'ha' bursts from several voices, fading out."""
    rng, total = random.Random(7), int(rate * 1.9)
    mix = [0.0] * total
    for voice in range(5):
        base = rng.uniform(170, 330)
        for k in range(6):
            start = int(rate * (k * 0.21 + rng.uniform(0, 0.07)))
            n = int(rate * 0.13)
            f0 = base * (1.0 - 0.025 * k) * rng.uniform(0.97, 1.03)
            for i in range(n):
                t = i / rate
                env = math.sin(math.pi * i / n) ** 1.3 * (1.0 - k * 0.12)
                tone = sum(a * math.sin(TAU * f0 * h * t) for h, a in ((1, 1.0), (2, 0.6), (3, 0.9), (4, 0.7), (5, 0.35)))
                if start + i < total:
                    mix[start + i] += (tone * 0.12 + rng.uniform(-1, 1) * 0.12) * env
    return mix


def rimshot(rate: int) -> list[float]:
    """Ba-dum-tss."""
    def drum(f: float, length: float) -> list[float]:
        return _tone(rate, length, lambda t: f * (1 - 0.5 * min(1.0, t * 12)), decay=22.0)
    gap, out = int(rate * 0.17), []
    out += [v * 0.9 for v in drum(150, 0.16)] + [0.0] * (gap - int(rate * 0.16))
    out += [v * 0.9 for v in drum(110, 0.18)] + [0.0] * (gap - int(rate * 0.18) + int(rate * 0.04))
    tss = _noise(rate, 0.6, 11)
    out += [v * math.exp(-6 * i / rate) * 0.55 for i, v in enumerate(tss)]
    return out


def record_scratch(rate: int) -> list[float]:
    n, noise = int(rate * 0.55), _noise(rate, 0.55, 5, 0.6)
    scratch = _tone(rate, 0.55, lambda t: 900 * math.exp(-5 * t) + 60, harmonics=(1.0, 0.7, 0.5))
    return [(scratch[i] * 0.6 + noise[i] * 0.7) * (1 - i / n) ** 0.5 for i in range(n)]


def sad_trombone(rate: int) -> list[float]:
    notes, out = ((233.1, 0.5), (220.0, 0.5), (207.7, 0.5), (196.0, 1.1)), []
    for i, (f, length) in enumerate(notes):
        slide = (lambda t, f=f: f * (1 - 0.06 * max(0.0, t - 0.5) / 0.6)) if i == 3 else (lambda t, f=f: f)
        out += [v * 0.45 for v in _tone(rate, length, slide, harmonics=(1.0, 0.8, 0.6, 0.4, 0.25), vibrato=0.02 if i == 3 else 0.0)]
    return out


def boing(rate: int) -> list[float]:
    return _tone(rate, 0.65, lambda t: 230 * (1 + 1.3 * math.exp(-3.5 * t) * math.cos(TAU * 7 * t)), harmonics=(1.0, 0.4), decay=3.5)


def honk(rate: int) -> list[float]:
    one = _tone(rate, 0.13, lambda t: 470, harmonics=(1.0, 0.8, 0.6, 0.5, 0.4))
    return [v * 0.45 for v in one + [0.0] * int(rate * 0.06) + one]


def crash(rate: int) -> list[float]:
    noise, thud = _noise(rate, 0.8, 21), _tone(rate, 0.5, lambda t: 90 * math.exp(-4 * t) + 40, decay=6.0)
    return [(noise[i] * math.exp(-5 * i / rate) * 0.8) + (thud[i] if i < len(thud) else 0.0) * 0.9 for i in range(len(noise))]


def cash(rate: int) -> list[float]:
    """Ka-ching: a drawer clack then a bright double bell."""
    click = [v * math.exp(-60 * i / rate) for i, v in enumerate(_noise(rate, 0.08, 31))]
    bell = lambda f, d: _tone(rate, 0.9, lambda t: f, harmonics=(1.0, 0.0, 0.5, 0.0, 0.25), decay=d)  # noqa: E731
    first, second = bell(2093, 4.0), bell(2637, 4.0)
    out = click + [0.0] * int(rate * 0.04)
    out += [a * 0.5 for a in first[: int(rate * 0.12)]]
    return out + [a * 0.55 for a in second]


def gasp(rate: int) -> list[float]:
    n, noise = int(rate * 0.4), _noise(rate, 0.4, 41, 0.35)
    return [noise[i] * 1.6 * math.sin(math.pi * (i / n) ** 0.7) for i in range(n)]


def cheer(rate: int) -> list[float]:
    """A crowd roar: dull noise swelling and fading, with some voices on top."""
    n, noise = int(rate * 1.6), _noise(rate, 1.6, 51, 0.25)
    voices = _tone(rate, 1.6, lambda t: 320 + 40 * math.sin(t * 9), harmonics=(1.0, 0.5, 0.3), vibrato=0.04)
    return [(noise[i] * 1.3 + voices[i] * 0.15) * math.sin(math.pi * i / n) ** 0.6 for i in range(n)]


def applause(rate: int) -> list[float]:
    rng, n = random.Random(61), int(rate * 1.8)
    out = [0.0] * n
    for _ in range(int(150 * 1.8)):
        at = int(rng.random() ** 0.8 * n)
        for j in range(int(rate * 0.012)):
            if at + j < n:
                out[at + j] += rng.uniform(-1, 1) * math.exp(-j / (rate * 0.003)) * rng.uniform(0.2, 0.7) * (1 - at / n * 0.6)
    return out


def splat(rate: int) -> list[float]:
    noise = _noise(rate, 0.4, 71, 0.2)
    thud = _tone(rate, 0.3, lambda t: 120 * math.exp(-8 * t) + 50, decay=9.0)
    return [noise[i] * math.exp(-9 * i / rate) * 1.2 + (thud[i] if i < len(thud) else 0.0) for i in range(len(noise))]


def slide_up(rate: int) -> list[float]:
    return [v * 0.5 for v in _tone(rate, 0.7, lambda t: 260 + 1500 * (t / 0.7) ** 1.5, vibrato=0.03)]


def slide_down(rate: int) -> list[float]:
    return [v * 0.5 for v in _tone(rate, 0.8, lambda t: 1500 - 1250 * (t / 0.8) ** 0.8, vibrato=0.03)]


def boom(rate: int) -> list[float]:
    noise = _noise(rate, 1.0, 81, 0.12)
    low = _tone(rate, 1.0, lambda t: 95 * math.exp(-1.8 * t) + 28, harmonics=(1.0, 0.5), decay=2.6)
    return [noise[i] * math.exp(-4 * i / rate) * 1.5 + low[i] * 1.1 for i in range(len(noise))]


def bonk(rate: int) -> list[float]:
    body = _tone(rate, 0.35, lambda t: 420 * math.exp(-9 * t) + 190, harmonics=(1.0, 0.5, 0.2), decay=12.0)
    return [v * 0.9 for v in body]


def sparkle(rate: int) -> list[float]:
    rng, out = random.Random(91), []
    for k in range(7):
        tone = _tone(rate, 0.28, lambda t, f=1500 + 250 * k + rng.uniform(0, 120): f, decay=9.0)
        out += [v * 0.3 for v in tone[: int(rate * 0.09)]]
        out += [0.0] * 0
    return out + [v * 0.3 for v in _tone(rate, 0.5, lambda t: 3136, decay=7.0)]


def doorbell(rate: int) -> list[float]:
    hi = _tone(rate, 0.6, lambda t: 659.3, harmonics=(1.0, 0.0, 0.4), decay=5.0)
    lo = _tone(rate, 0.9, lambda t: 523.3, harmonics=(1.0, 0.0, 0.4), decay=4.0)
    return [v * 0.5 for v in hi[: int(rate * 0.4)]] + [v * 0.5 for v in lo]


def quack(rate: int) -> list[float]:
    one = _tone(rate, 0.22, lambda t: 420 - 140 * (t / 0.22), harmonics=(1.0, 0.9, 0.8, 0.7, 0.5, 0.4), vibrato=0.05)
    return [v * 0.45 for v in one + [0.0] * int(rate * 0.08) + one]


def bark(rate: int) -> list[float]:
    body = _tone(rate, 0.16, lambda t: 380 - 150 * (t / 0.16), harmonics=(1.0, 0.8, 0.6, 0.5), decay=10.0)
    breath = _noise(rate, 0.16, 101, 0.5)
    return [body[i] * 0.55 + breath[i] * 0.35 * math.exp(-15 * i / rate) for i in range(len(body))]


SOUNDS: dict[str, Callable[[int], list[float]]] = {
    "whoosh": lambda r: whoosh(r, 0.45), "swoosh": lambda r: whoosh(r, 0.7, seed=3), "pop": pop, "ding": ding,
    "beep": beep, "title": riser,
    "laugh": laugh, "rimshot": rimshot, "record_scratch": record_scratch, "sad_trombone": sad_trombone, "boing": boing,
    "honk": honk, "crash": crash, "cash": cash, "gasp": gasp, "cheer": cheer, "applause": applause, "splat": splat,
    "slide_up": slide_up, "slide_down": slide_down, "boom": boom, "bonk": bonk, "sparkle": sparkle, "doorbell": doorbell,
    "quack": quack, "bark": bark,
}
COMEDY = ("laugh", "rimshot", "record_scratch", "sad_trombone", "boing", "honk", "crash", "cash", "gasp", "cheer", "applause",
          "splat", "slide_up", "slide_down", "boom", "bonk", "sparkle", "doorbell")
GAIN = {"whoosh": 0.35, "swoosh": 0.45, "pop": 0.5, "ding": 0.5, "beep": 0.4, "title": 0.55}
GAIN.update({name: 0.7 for name in SOUNDS if name not in GAIN})
GAIN.update({"laugh": 0.8, "cheer": 0.6, "applause": 0.55, "boom": 0.7, "record_scratch": 0.65})


POSE_SOUNDS = {"think": "pop", "shrug": "pop", "laugh": "laugh", "cheer": "cheer", "cry": "sad_trombone",
               "jump": "boing", "clap": "applause"}
PROP_SOUNDS = {"money": ("cash", 0.6), "duck": ("quack", 0.9), "clown": ("honk", 0.7), "rocket": ("boom", 0.4),
               "dog": ("bark", 0.9), "banana_peel": ("slide_down", 0.7), "anvil": ("crash", 0.5), "piano": ("crash", 0.6),
               "ufo": ("slide_up", 0.5), "bomb": ("boom", 1.4), "cannon": ("boom", 0.7), "trampoline": ("boing", 0.6),
               "piggybank": ("cash", 0.7), "treasure_chest": ("sparkle", 0.5), "heart": ("sparkle", 0.5), "robot": ("beep", 0.8), "doorbell": ("doorbell", 0.5)}


def events_for(plans: Sequence, max_alarm: float = 6.0) -> list[Cue]:
    """Cues for each beat: a whoosh at every scene change, plus sounds for cards, counters, alarms and bubbles."""
    cues: list[Cue] = []
    last_auto = -99.0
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
            if ch.pose in POSE_SOUNDS:
                cues.append((start + 0.6, POSE_SOUNDS[ch.pose]))
                break
        auto_free = start - last_auto >= 3.0  # props make a noise, but not in every beat
        for prop in scene.props:
            if prop.name in PROP_SOUNDS and auto_free:
                sound, delay = PROP_SOUNDS[prop.name]
                cues.append((start + delay, sound))
                last_auto = start
                break
        for effect in scene.sfx:
            when = {"start": 0.4, "mid": plan.duration * 0.5, "end": max(0.3, plan.duration - 0.25)}[effect.at]
            cues.append((start + when, effect.name))
    return [c for c in cues if c[0] >= 0]


def render_track(cues: Sequence[Cue], duration: float, out_path: Path, rate: int = 24000) -> Path:
    """Mix the cues into a mono WAV of `duration` seconds."""
    total = int(duration * rate)
    mix = [0.0] * total
    cache: dict[str, list[float]] = {}
    for time, name in cues:
        if name not in SOUNDS:
            continue
        if name not in cache:  # every sound is levelled to the same peak, then GAIN sets how loud it sits
            raw = SOUNDS[name](rate)
            top = max((abs(v) for v in raw), default=0.0) or 1.0
            cache[name] = [v / top for v in raw]
        samples = cache[name]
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
