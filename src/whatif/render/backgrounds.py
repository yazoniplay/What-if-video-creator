"""Code-drawn backgrounds. Each returns SVG for a W x H frame.

All settings share one convention: the floor starts at FLOOR * H and
characters stand on a ground line just below it.
"""

from __future__ import annotations

import math
import random
from typing import Callable

from whatif.render.svg import (
    Canvas, circle, darken, el, ellipse, group, lighten, line, mix, path, rect,
)

FLOOR = 0.70  # fraction of H where the floor (or ground) begins

# Per-setting palettes tuned to the flat, muted look of the reference.
_PALETTES = {
    "hospital": dict(wall="#58858a", floor="#303841", trim="#4a6f73"),
    "classroom": dict(wall="#7d8f6b", floor="#5a4a3c", trim="#6a7d5a"),
    "home": dict(wall="#8a6f66", floor="#4a3a34", trim="#755b53"),
    "office": dict(wall="#6b7a8c", floor="#394049", trim="#5b6a7b"),
}

_TOD_TINT = {"day": (None, 0.0), "dusk": ("#e08a4a", 0.28), "night": ("#0b1430", 0.58)}


def tint(color: str, tod: str) -> str:
    target, amount = _TOD_TINT[tod]
    return mix(color, target, amount) if target else color


def _room(cv: Canvas, w: int, h: int, pal: dict, tod: str) -> str:
    fy = h * FLOOR
    wall = tint(pal["wall"], tod)
    wall_fill = cv.linear([(0, lighten(wall, 0.05)), (1, darken(wall, 0.12))])
    floor_fill = cv.linear([(0, tint(pal["floor"], tod)), (1, darken(tint(pal["floor"], tod), 0.3))])
    return (
        rect(0, 0, w, fy, wall_fill)
        + rect(0, fy - h * 0.02, w, h * 0.02, tint(pal["trim"], tod))
        + rect(0, fy, w, h - fy, floor_fill)
    )


def _window(x: float, y: float, w: float, h: float, tod: str) -> str:
    sky = {"day": "#9eb2d0", "dusk": "#e6a06a", "night": "#16224a"}[tod]
    frame = "#d9dde2" if tod == "day" else "#8b93a3"
    out = rect(x - 8, y - 8, w + 16, h + 16, frame, rx=4) + rect(x, y, w, h, sky)
    out += rect(x + w / 2 - 3, y, 6, h, frame) + rect(x, y + h / 2 - 3, w, 6, frame)
    if tod == "night":
        out += circle(x + w * 0.76, y + h * 0.26, h * 0.11, "#f1efd8")
    return out


def hospital(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["hospital"], tod)
    body += _window(w * 0.06, h * 0.14, w * 0.15, h * 0.26, tod)
    # Wall clock
    body += circle(w * 0.5, h * 0.17, h * 0.05, "#e9ecef") + circle(w * 0.5, h * 0.17, h * 0.043, "#f7f8f8")
    # Cabinet with counter
    body += rect(w * 0.26, fy - h * 0.2, w * 0.26, h * 0.2, "#545761")
    body += rect(w * 0.255, fy - h * 0.215, w * 0.27, h * 0.02, "#6b727b")
    body += rect(w * 0.26, fy - h * 0.34, w * 0.26, h * 0.1, "#4a6f73", opacity=0.9)
    for i in range(3):
        body += rect(w * 0.268 + i * w * 0.085, fy - h * 0.19, w * 0.075, h * 0.17, "#4c4f59", stroke="#3d4049", stroke_width=2)
    # Hospital bed with monitor on a stand
    bx = w * 0.64
    body += rect(bx, fy - h * 0.15, w * 0.24, h * 0.07, "#8ea5c0", rx=10)
    body += rect(bx, fy - h * 0.2, w * 0.045, h * 0.12, "#c9d2dc", rx=6)
    body += line(bx + w * 0.01, fy - h * 0.08, bx + w * 0.01, fy - h * 0.02, "#2b2f36", 5)
    body += line(bx + w * 0.23, fy - h * 0.08, bx + w * 0.23, fy - h * 0.02, "#2b2f36", 5)
    body += line(w * 0.93, fy - h * 0.02, w * 0.93, fy - h * 0.3, "#2b2f36", 5)
    body += rect(w * 0.905, fy - h * 0.4, w * 0.05, h * 0.1, "#20262c", rx=4)
    # Cross sign
    body += rect(w * 0.8, h * 0.13, w * 0.03, h * 0.07, "#e9ecef") + rect(
        w * 0.785, h * 0.1475, w * 0.06, h * 0.025, "#e9ecef")
    return body


def street(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    sky_top, sky_bot = {"day": ("#5d86b5", "#b9d0e4"), "dusk": ("#4a3a6b", "#e8996a"),
                        "night": ("#070c20", "#1b2a52")}[tod]
    body = rect(0, 0, w, fy, cv.linear([(0, sky_top), (1, sky_bot)]))
    if tod == "night":
        for _ in range(60):
            body += circle(rng.uniform(0, w), rng.uniform(0, fy * 0.6), rng.choice((1.2, 1.8, 2.4)),
                           "#f1efd8", opacity=rng.uniform(0.4, 0.95))
        body += circle(w * 0.84, h * 0.14, h * 0.05, "#f1efd8")
    # Two skyline layers
    for layer, (base, hi, shade) in enumerate(((0.62, 0.30, 0.0), (0.7, 0.22, 0.12))):
        col = tint(darken("#5f6f86", shade + 0.1 * layer), tod)
        x = -20.0
        while x < w:
            bw = rng.uniform(w * 0.05, w * 0.11)
            bh = rng.uniform(h * 0.08, h * hi)
            body += rect(x, h * base - bh + h * (0.08 if layer == 0 else 0.0), bw, bh + h * 0.1, col)
            if tod != "day" and layer == 1:
                for wy in range(int(h * base - bh + 18), int(h * base), 34):
                    for wx in range(int(x + 12), int(x + bw - 14), 26):
                        if rng.random() < 0.45:
                            body += rect(wx, wy, 11, 16, "#f0c96a", opacity=0.85)
            x += bw + rng.uniform(0, 8)
    # Road and pavement
    body += rect(0, fy, w, h - fy, cv.linear([(0, tint("#3b3f46", tod)), (1, darken(tint("#3b3f46", tod), 0.3))]))
    body += rect(0, fy, w, h * 0.035, tint("#7a7f87", tod))
    for i in range(7):
        body += rect(i * w / 6.2, h * 0.88, w * 0.07, h * 0.012, tint("#d8d8d0", tod), opacity=0.8)
    # Street lamp
    lx = w * 0.88
    body += line(lx, fy, lx, h * 0.3, tint("#2d3138", tod), 8) + line(lx, h * 0.3, lx - w * 0.04, h * 0.3, tint("#2d3138", tod), 8)
    body += circle(lx - w * 0.045, h * 0.31, 14, "#ffe7a0" if tod != "day" else "#cfd3d8")
    return body


def classroom(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["classroom"], tod)
    body += rect(w * 0.18, h * 0.13, w * 0.46, h * 0.3, "#2f4a3f", stroke="#8b6b4a", stroke_width=10)
    for i, frac in enumerate((0.55, 0.8, 0.4)):
        yy = h * (0.2 + 0.07 * i)
        body += line(w * 0.23, yy, w * (0.23 + 0.3 * frac), yy, "#e8ece8", 4, opacity=0.8)
    body += rect(w * 0.24, h * 0.425, w * 0.14, h * 0.012, "#8b6b4a")
    body += _window(w * 0.74, h * 0.14, w * 0.18, h * 0.28, tod)
    body += circle(w * 0.68, h * 0.17, h * 0.04, "#e9ecef")
    for dx in (0.12, 0.74):
        x, y = w * dx, fy + h * 0.06
        body += rect(x, y - h * 0.1, w * 0.13, h * 0.02, "#a98a62", rx=3)
        for lx in (x + 10, x + w * 0.13 - 14):
            body += line(lx, y - h * 0.08, lx, y + h * 0.1, "#3a3e44", 5)
        body += rect(x + w * 0.04, y - h * 0.13, w * 0.04, h * 0.03, "#c85a54")
    return body


def home(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["home"], tod)
    body += _window(w * 0.1, h * 0.15, w * 0.17, h * 0.27, tod)
    # Sofa
    sx, sw = w * 0.34, w * 0.3
    body += rect(sx, fy - h * 0.2, sw, h * 0.14, "#5c6f8a", rx=18)
    body += rect(sx - w * 0.02, fy - h * 0.13, sw + w * 0.04, h * 0.1, "#6a7e9c", rx=14)
    body += rect(sx + w * 0.02, fy - h * 0.17, w * 0.06, h * 0.07, "#d5a45a", rx=8)
    # Picture frames, lamp, rug
    body += rect(w * 0.42, h * 0.16, w * 0.1, h * 0.14, "#2f3438", rx=3) + rect(
        w * 0.425, h * 0.17, w * 0.09, h * 0.12, "#7da0a6")
    body += rect(w * 0.72, fy - h * 0.34, w * 0.01, h * 0.34, "#2b2f36")
    body += path(f"M{w * 0.69:.0f},{fy - h * 0.34:.0f} h{w * 0.07:.0f} l-{w * 0.012:.0f},-{h * 0.07:.0f} h-{w * 0.046:.0f} Z",
                 "#e9c46a" if tod != "day" else "#cfb26a")
    body += ellipse(w * 0.5, h * 0.9, w * 0.32, h * 0.05, "#7a4a46", opacity=0.55)
    return body


def office(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["office"], tod)
    body += rect(w * 0.08, h * 0.12, w * 0.5, h * 0.3, "#8fb0c8" if tod == "day" else "#1f2d52")
    for i in range(1, 4):
        body += rect(w * 0.08 + i * w * 0.125 - 3, h * 0.12, 6, h * 0.3, "#c9d2dc")
    body += rect(w * 0.64, fy - h * 0.18, w * 0.28, h * 0.02, "#8a8f98")
    body += rect(w * 0.65, fy - h * 0.16, w * 0.02, h * 0.16, "#4a5059") + rect(w * 0.89, fy - h * 0.16, w * 0.02, h * 0.16, "#4a5059")
    body += rect(w * 0.72, fy - h * 0.3, w * 0.1, h * 0.12, "#20262c", rx=4) + rect(
        w * 0.725, fy - h * 0.295, w * 0.09, h * 0.1, "#6fa8c9")
    body += rect(w * 0.765, fy - h * 0.18, w * 0.01, h * 0.025, "#20262c")
    body += rect(w * 0.82, h * 0.16, w * 0.1, h * 0.12, "#3a4452") + rect(w * 0.83, h * 0.18, w * 0.08, h * 0.01, "#9aa6b5")
    return body


def desert(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    sky_top, sky_bot = {"day": ("#d98c4a", "#f3d9a6"), "dusk": ("#5b3a6e", "#f09a55"),
                        "night": ("#090d24", "#2a2c58")}[tod]
    body = rect(0, 0, w, fy, cv.linear([(0, sky_top), (1, sky_bot)]))
    body += circle(w * 0.22, h * 0.3 if tod != "day" else h * 0.2, h * 0.09,
                   "#fff1c4" if tod == "night" else "#ffe08a", opacity=0.95)
    for k, (base, col) in enumerate(((0.62, "#b4714a"), (0.68, "#a05f40"))):
        pts, x = [f"0,{fy}"], 0.0
        while x <= w + 100:
            pts.append(f"{x:.0f},{h * base - rng.uniform(0, h * 0.09):.0f}")
            x += w / 7
        pts.append(f"{w},{fy}")
        body += el_poly(pts, tint(col, tod))
    body += rect(0, fy, w, h - fy, cv.linear([(0, tint("#d9a566", tod)), (1, tint("#a8763f", tod))]))
    for dx in (0.76, 0.86):
        x = w * dx
        body += rect(x - 9, h * 0.52, 18, h * 0.2, tint("#4f7a4a", tod), rx=9)
        body += rect(x - 46, h * 0.58, 14, h * 0.07, tint("#4f7a4a", tod), rx=7) + rect(x - 46, h * 0.64, 46, 14, tint("#4f7a4a", tod), rx=7)
        body += rect(x + 32, h * 0.56, 14, h * 0.07, tint("#4f7a4a", tod), rx=7) + rect(x, h * 0.62, 46, 14, tint("#4f7a4a", tod), rx=7)
    return body


def el_poly(points: list[str], fill: str) -> str:
    return f'<polygon points="{" ".join(points)}" fill="{fill}"/>'


def forest(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    sky_top, sky_bot = {"day": ("#6fa2c4", "#cfe3d4"), "dusk": ("#51406e", "#e69a66"),
                        "night": ("#060b1c", "#1a2b44")}[tod]
    body = rect(0, 0, w, fy, cv.linear([(0, sky_top), (1, sky_bot)]))
    for layer, (base, col) in enumerate((("0.64", "#4d7a63"), ("0.7", "#2f5a48"))):
        x = -30.0
        while x < w + 30:
            th = rng.uniform(h * 0.18, h * 0.38)
            tw = th * 0.42
            fy_ = h * float(base)
            body += el_poly([f"{x:.0f},{fy_:.0f}", f"{x + tw / 2:.0f},{fy_ - th:.0f}", f"{x + tw:.0f},{fy_:.0f}"], tint(col, tod))
            x += tw * rng.uniform(0.55, 0.85)
    body += rect(0, fy, w, h - fy, cv.linear([(0, tint("#3d6b44", tod)), (1, darken(tint("#3d6b44", tod), 0.3))]))
    body += path(f"M{w * 0.3:.0f},{h:.0f} Q{w * 0.5:.0f},{h * 0.8:.0f} {w * 0.7:.0f},{h:.0f} Z", tint("#6f5a40", tod), opacity=0.75)
    return body


def space(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    body = rect(0, 0, w, h, cv.radial([(0, "#1b2250"), (1, "#05070f")], 0.7, 0.4, 0.9))
    for _ in range(140):
        body += circle(rng.uniform(0, w), rng.uniform(0, h * 0.8), rng.choice((1, 1.5, 2.2)), "#f4f1e0",
                       opacity=rng.uniform(0.3, 1.0))
    body += circle(w * 0.2, h * 0.28, h * 0.14, cv.radial([(0, "#e0a370"), (1, "#7a4a3a")], 0.35, 0.35, 0.7))
    body += ellipse(w * 0.2, h * 0.28, h * 0.24, h * 0.04, "none", stroke="#d9c59a", stroke_width=5, opacity=0.7)
    body += rect(0, h * FLOOR, w, h * (1 - FLOOR), cv.linear([(0, "#3a3f55"), (1, "#14172a")]))
    for cx, cy, r in ((0.2, 0.86, 0.04), (0.55, 0.9, 0.03), (0.8, 0.84, 0.05)):
        body += ellipse(w * cx, h * cy, w * r, h * r * 0.35, "#2a2e44", stroke="#4b5170", stroke_width=3)
    return body


BACKGROUNDS: dict[str, Callable[[Canvas, int, int, str, random.Random], str]] = {
    "hospital": hospital, "street": street, "classroom": classroom, "home": home,
    "office": office, "desert": desert, "forest": forest, "space": space,
}


def draw_background(cv: Canvas, setting: str, tod: str, seed: int = 7) -> str:
    rng = random.Random(f"{setting}-{tod}-{seed}")
    return group(BACKGROUNDS.get(setting, street)(cv, cv.width, cv.height, tod, rng))


# ---------------------------------------------------------------- ambient motion
# Moving background details are drawn per frame, on top of the cached static
# background and behind the characters. They are pure functions of time t.

def _clock(cx: float, cy: float, r: float, t: float, phase: float = 0.0) -> str:
    def hand(angle: float, length: float, width: float, color: str) -> str:
        import math
        a = math.radians(angle - 90)
        return line(cx, cy, cx + math.cos(a) * length, cy + math.sin(a) * length, color, width)

    minute = (t / 60.0 * 360.0 + 200 + phase) % 360
    hour = (minute / 12.0 + 40) % 360
    return (hand(hour, r * 0.5, 3.5, "#2b2f36") + hand(minute, r * 0.75, 3, "#2b2f36")
            + hand(t * 6.0 % 360, r * 0.8, 1.6, "#c0392b") + circle(cx, cy, 3.5, "#2b2f36"))


def _ecg(w: float, h: float, t: float) -> str:
    fy = h * FLOOR
    left, right = w * 0.91, w * 0.95
    mid, amp, period = fy - h * 0.35, h * 0.032, 46.0
    shift = (t * 70.0) % period
    pts = []
    x = left - period
    while x < right + period:
        for dx, dy in ((0, 0), (10, 0), (14, -0.45), (18, 0.25), (22, -1.0), (27, 0.55), (31, 0),
                       (38, 0.0), (42, -0.25), (46, 0)):
            pts.append((x + dx + shift, mid - dy * amp))
        x += period
    visible = [f"{px:.1f},{py:.1f}" for px, py in pts if left - 8 <= px <= right + 8]
    clip = f'<clipPath id="ecgclip"><rect x="{left}" y="{mid - amp * 1.3}" width="{right - left}" height="{amp * 2.6}"/></clipPath>'
    trace = f'<polyline points="{" ".join(visible)}" fill="none" stroke="#7fe3a3" stroke-width="3" stroke-linejoin="round" clip-path="url(#ecgclip)"/>'
    return clip + trace


def _cloud(x: float, y: float, s: float, color: str, opacity: float) -> str:
    return group(
        ellipse(x, y, 90 * s, 28 * s, color) + ellipse(x - 50 * s, y + 6 * s, 60 * s, 22 * s, color)
        + ellipse(x + 58 * s, y + 8 * s, 64 * s, 22 * s, color) + ellipse(x + 8 * s, y - 18 * s, 50 * s, 26 * s, color),
        opacity=opacity)


def _clouds(w: float, h: float, t: float, tod: str, rng: random.Random, y_max: float = 0.35) -> str:
    color = {"day": "#ffffff", "dusk": "#f2c9a8", "night": "#2a3358"}[tod]
    out = ""
    for _ in range(4):
        base, y, s, speed = rng.uniform(0, w), rng.uniform(0.07, y_max) * h, rng.uniform(0.7, 1.4), rng.uniform(12, 26)
        out += _cloud((base + t * speed) % (w + 400) - 200, y, s, color, 0.55 if tod != "night" else 0.25)
    return out


def _car(x: float, y: float, color: str, tod: str) -> str:
    glass = "#9fb7cf" if tod == "day" else "#59708f"
    lights = "#ffe7a0" if tod != "day" else "#e8eaee"
    return (rect(x, y - 44, 190, 44, color, rx=10) + rect(x + 38, y - 76, 104, 40, color, rx=14)
            + rect(x + 48, y - 70, 38, 28, glass, rx=5) + rect(x + 92, y - 70, 38, 28, glass, rx=5)
            + circle(x + 44, y, 17, "#17191d") + circle(x + 148, y, 17, "#17191d")
            + circle(x + 44, y, 7, "#8a8f98") + circle(x + 148, y, 7, "#8a8f98")
            + rect(x + 184, y - 32, 8, 10, lights, rx=3))


def _twinkle(w: float, h: float, t: float, rng: random.Random, count: int = 14) -> str:
    import math
    out = ""
    for i in range(count):
        px, py = rng.uniform(0, w), rng.uniform(0, h * 0.5)
        out += circle(px, py, 2.4, "#f4f1e0", opacity=0.2 + 0.7 * (0.5 + 0.5 * math.sin(t * 2.2 + i * 1.9)))
    return out


def draw_ambient(setting: str, tod: str, t: float, w: int, h: int, seed: int = 7) -> str:
    """Moving background details for time t (seconds into the beat)."""
    rng = random.Random(f"ambient-{setting}-{seed}")
    fy = h * FLOOR
    if setting == "hospital":
        return _clock(w * 0.5, h * 0.17, h * 0.043, t) + _ecg(w, h, t)
    if setting == "classroom":
        return _clock(w * 0.68, h * 0.17, h * 0.036, t, 90)
    if setting == "street":
        out = _clouds(w, h, t, tod, rng, 0.28) if tod != "night" else _twinkle(w, h, t, rng)
        for lane, (period, phase, color) in enumerate(((13.0, 3.0, "#b2453b"), (17.0, 9.0, "#3f6fa3"))):
            progress = ((t + phase) % period) / period
            x = -260 + progress * (w + 520)
            out += _car(x, h * (0.80 + 0.03 * lane), color, tod)
        return out
    if setting in ("desert", "forest"):
        return _clouds(w, h, t, tod, rng, 0.25) if tod != "night" else _twinkle(w, h, t, rng, 10)
    if setting == "space":
        out = _twinkle(w, h, t, rng, 22)
        progress = (t % 6.0) / 6.0
        if progress < 0.3:
            k = progress / 0.3
            x, y = w * (0.9 - 0.5 * k), h * (0.08 + 0.3 * k)
            out += line(x, y, x + 120 * (1 - k * 0.3), y - 40 * (1 - k * 0.3), "#f4f1e0", 3, opacity=1 - k)
        return out
    return ""


def draw_dust(t: float, w: int, h: int, seed: int = 7, count: int = 26) -> str:
    """Slow floating specks of light, in front of everything."""
    import math
    rng = random.Random(f"dust-{seed}")
    out = ""
    for i in range(count):
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        drift, rise = rng.uniform(-9, 9), rng.uniform(5, 16)
        r, phase = rng.uniform(1.6, 3.8), rng.uniform(0, 6.28)
        x, y = (x0 + drift * t) % w, (y0 - rise * t) % h
        out += circle(x, y, r, "#fff6e0", opacity=0.12 + 0.3 * (0.5 + 0.5 * math.sin(t * 0.9 + phase)))
    return out


# ------------------------------------------------------------ more settings
_PALETTES.update({
    "kitchen": dict(wall="#6f9a92", floor="#4a4038", trim="#5d8880"),
    "bedroom": dict(wall="#7a7fa6", floor="#4a3f4a", trim="#686d92"),
    "restaurant": dict(wall="#8a5a48", floor="#3d2f29", trim="#6f4536"),
})


def kitchen(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["kitchen"], tod)
    body += _window(w * 0.36, h * 0.12, w * 0.2, h * 0.22, tod)
    body += rect(w * 0.34, h * 0.34, w * 0.24, h * 0.012, "#d9dde2")
    for i, dx in enumerate((0.38, 0.45, 0.52)):
        body += rect(w * dx, h * 0.3, w * 0.025, h * 0.04, "#b86a4a") + circle(w * (dx + 0.0125), h * 0.29, h * 0.022, "#4a8a56")
    body += rect(0, fy - h * 0.2, w, h * 0.2, tint("#5f8f86", tod))
    for i in range(8):
        body += rect(i * w / 8 + 6, fy - h * 0.19, w / 8 - 12, h * 0.17, tint("#6a9c92", tod), stroke=tint("#4d7a72", tod), stroke_width=2) + rect(
            i * w / 8 + w / 16 - 28, fy - h * 0.165, 56, 7, "#d9b44a", rx=3)
    body += rect(0, fy - h * 0.215, w, h * 0.02, tint("#d9a066", tod))
    for x in (0.04, 0.66, 0.82):
        body += rect(w * x, h * 0.1, w * 0.13, h * 0.16, tint("#5a8880", tod), stroke=tint("#4d7a72", tod), stroke_width=2, rx=4)
    return body


def bedroom(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["bedroom"], tod)
    body += _window(w * 0.62, h * 0.13, w * 0.2, h * 0.28, tod)
    body += rect(w * 0.58, h * 0.1, w * 0.04, h * 0.36, "#c9707a", rx=6) + rect(w * 0.82, h * 0.1, w * 0.04, h * 0.36, "#c9707a", rx=6)
    body += rect(w * 0.12, h * 0.16, w * 0.1, h * 0.15, "#e8d3a8", stroke="#7d6244", stroke_width=6) + circle(w * 0.17, h * 0.235, h * 0.04, "#e0554a")
    body += ellipse(w * 0.5, h * 0.9, w * 0.3, h * 0.045, "#5a4a8a", opacity=0.5)
    return body


def restaurant(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["restaurant"], tod)
    body += rect(0, fy - h * 0.24, w, h * 0.24, tint("#5a3a2e", tod))
    for i in range(3):
        wx = w * (0.08 + i * 0.32)
        body += _window(wx, h * 0.1, w * 0.2, h * 0.26, tod)
    for i in range(4):
        lx = w * (0.15 + i * 0.23)
        body += line(lx, 0, lx, h * 0.1, "#2b2f36", 3) + path(f"M{lx - 36:.0f},{h * 0.15:.0f} Q{lx:.0f},{h * 0.05:.0f} {lx + 36:.0f},{h * 0.15:.0f} Z", "#d9a066") + circle(lx, h * 0.17, 90, "#ffd98a", opacity=0.12)
    return body


def _grass(cv: Canvas, w: int, h: int, tod: str, light: str = "#6fae5a") -> str:
    fy = h * FLOOR
    return rect(0, fy, w, h - fy, cv.linear([(0, tint(light, tod)), (1, darken(tint(light, tod), 0.3))]))


def _sky(cv: Canvas, w: int, h: int, tod: str, rng: random.Random, to: float = 0.7) -> str:
    top, bot = {"day": ("#6fa2d4", "#cfe6f2"), "dusk": ("#4f4073", "#f0a06a"), "night": ("#070c20", "#1b2a52")}[tod]
    out = rect(0, 0, w, h * to, cv.linear([(0, top), (1, bot)]))
    if tod == "night":
        out += "".join(circle(rng.uniform(0, w), rng.uniform(0, h * 0.5), rng.choice((1.2, 1.8, 2.4)), "#f1efd8", opacity=rng.uniform(0.4, 0.95)) for _ in range(50))
        out += circle(w * 0.84, h * 0.14, h * 0.05, "#f1efd8")
    else:
        out += circle(w * 0.84, h * 0.15, h * 0.06, "#fff2b0" if tod == "day" else "#ffd08a", opacity=0.95)
    return out


def playground(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _sky(cv, w, h, tod, rng)
    for k, (base, col) in enumerate(((0.62, "#7fae6a"), (0.68, "#5f9a55"))):
        pts, x = [f"0,{fy}"], 0.0
        while x <= w + 100:
            pts.append(f"{x:.0f},{h * base - rng.uniform(0, h * 0.06):.0f}")
            x += w / 6
        pts.append(f"{w},{fy}")
        body += el_poly(pts, tint(col, tod))
    body += _grass(cv, w, h, tod)
    body += rect(0, fy + h * 0.02, w, h * 0.05, tint("#c9a66a", tod), opacity=0.7)
    return body


def park(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _sky(cv, w, h, tod, rng)
    x = -30.0
    while x < w + 30:
        r = rng.uniform(h * 0.08, h * 0.14)
        body += rect(x - 6, h * 0.5, 12, h * 0.15, tint("#6b4a35", tod)) + circle(x, h * 0.49, r, tint(rng.choice(("#3f7a4a", "#4a8a56", "#35693f")), tod))
        x += rng.uniform(w * 0.08, w * 0.14)
    body += _grass(cv, w, h, tod, "#5fa04e")
    body += path(f"M{w * 0.35:.0f},{h:.0f} Q{w * 0.5:.0f},{h * 0.76:.0f} {w * 0.65:.0f},{h:.0f} Z", tint("#cdb88a", tod))
    return body


def beach(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _sky(cv, w, h, tod, rng, 0.58)
    body += rect(0, h * 0.58, w, fy - h * 0.58, cv.linear([(0, tint("#3f86b8", tod)), (1, tint("#2f6a98", tod))]))
    body += rect(0, fy, w, h - fy, cv.linear([(0, tint("#e6cf9a", tod)), (1, darken(tint("#e6cf9a", tod), 0.25))]))
    body += path(f"M0,{fy:.0f} Q{w * 0.25:.0f},{fy - 22:.0f} {w * 0.5:.0f},{fy:.0f} T{w:.0f},{fy:.0f} V{fy + 10:.0f} H0 Z", tint("#f4f1e4", tod), opacity=0.85)
    return body


BACKGROUNDS.update({"kitchen": kitchen, "bedroom": bedroom, "restaurant": restaurant,
                    "playground": playground, "park": park, "beach": beach})

_old_ambient = draw_ambient


def draw_ambient(setting: str, tod: str, t: float, w: int, h: int, seed: int = 7) -> str:  # noqa: F811
    rng = random.Random(f"ambient-{setting}-{seed}")
    if setting in ("playground", "park") and tod != "night":
        return _clouds(w, h, t, tod, rng, 0.3)
    if setting == "beach":
        out = _clouds(w, h, t, tod, rng, 0.3) if tod != "night" else _twinkle(w, h, t, rng)
        fy = h * FLOOR
        for i in range(5):
            y = h * 0.6 + i * (fy - h * 0.6) / 5.5
            amp = 5 + i * 1.5
            d = f"M0,{y:.1f} " + " ".join(
                f"L{x:.0f},{y + amp * math.sin(x / 90 + t * (0.9 + i * 0.15) + i):.1f}" for x in range(0, w + 40, 40))
            out += path(d, "none", stroke="#ffffff", stroke_width=3, opacity=0.3)
        return out
    if setting == "restaurant":
        return _twinkle(w, h, t, rng, 5) if tod == "night" else ""
    return _old_ambient(setting, tod, t, w, h, seed)


# Window rectangles (x, y, w, h as fractions of the frame) for rooms with a single window.
WINDOWS = {"hospital": (0.06, 0.14, 0.15, 0.26), "classroom": (0.74, 0.14, 0.18, 0.28), "home": (0.10, 0.15, 0.17, 0.27),
           "kitchen": (0.36, 0.12, 0.20, 0.22), "bedroom": (0.62, 0.13, 0.20, 0.28)}
_LIGHT = {"day": ("#fff3c4", 0.30), "dusk": ("#ffae6a", 0.30), "night": ("#9db8ff", 0.16)}
OUTDOOR = ("street", "park", "playground", "beach", "forest", "desert")


def window_light(cv: Canvas, setting: str, tod: str, w: int, h: int) -> str:
    """A soft beam falling from the window across the wall and floor."""
    box = WINDOWS.get(setting)
    if not box:
        return ""
    color, strength = _LIGHT[tod]
    x, y, bw, bh = box[0] * w, box[1] * h, box[2] * w, box[3] * h
    reach = w * 0.2 * (1 if x < w * 0.5 else -1)  # the beam leans away from the window
    floor_y = h * 0.93
    beam = el("polygon", points=f"{x:.0f},{y + bh:.0f} {x + bw:.0f},{y + bh:.0f} {x + bw + reach:.0f},{floor_y:.0f} {x + reach * 0.6:.0f},{floor_y:.0f}",
              fill=color, opacity=strength)
    return group(beam, filter=cv.blur(18))


def draw_weather(kind: str, t: float, w: int, h: int, seed: int = 7) -> str:
    """Rain or snow falling over the whole frame; every particle is a pure function of time."""
    rng = random.Random(seed * 31 + (1 if kind == "rain" else 2))
    out = ""
    if kind == "rain":
        out += rect(0, 0, w, h, "#0b1c2c", opacity=0.22)
        for _ in range(150):
            x0, speed, ln = rng.uniform(-0.1, 1.0) * w, rng.uniform(1.4, 2.2), rng.uniform(26, 46)
            y = ((t * speed * 0.9 + rng.random()) % 1.0) * (h + 80) - 40
            x = x0 - y * 0.18
            out += line(x, y, x - ln * 0.18, y + ln, "#cfe3f5", 2.2, opacity=0.5)
    elif kind == "snow":
        for _ in range(110):
            x0, speed, size = rng.random() * w, rng.uniform(0.12, 0.3), rng.uniform(3, 8)
            phase = rng.random() * 6.28
            y = ((t * speed + rng.random()) % 1.0) * (h + 40) - 20
            x = x0 + 26 * math.sin(t * 0.9 + phase)
            out += circle(x, y, size, "#ffffff", opacity=0.85)
    return group(out)


# ------------------------------------------------------------- more places
_PALETTES.update({
    "laboratory": dict(wall="#6f8a90", floor="#2f3a40", trim="#5a767c"),
    "library": dict(wall="#7a5f48", floor="#3a2f28", trim="#5e4836"),
    "store": dict(wall="#8a9fb0", floor="#3c4148", trim="#6f8394"),
    "gym": dict(wall="#5e6a78", floor="#34363a", trim="#4a5562"),
})


def laboratory(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["laboratory"], tod)
    body += rect(w * 0.08, h * 0.12, w * 0.2, h * 0.16, "#10181c", rx=8, stroke="#9fb3b5", stroke_width=5)
    body += path(f"M{w * 0.1:.0f},{h * 0.22:.0f} l{w * 0.03:.0f},-{h * 0.05:.0f} l{w * 0.03:.0f},{h * 0.07:.0f} l{w * 0.03:.0f},-{h * 0.09:.0f} l{w * 0.03:.0f},{h * 0.06:.0f} l{w * 0.03:.0f},-{h * 0.02:.0f}",
                 "none", stroke="#6fe08c", stroke_width=5, stroke_linejoin="round")
    body += rect(w * 0.55, h * 0.14, w * 0.38, h * 0.014, "#b9c4c8") + rect(w * 0.55, h * 0.27, w * 0.38, h * 0.014, "#b9c4c8")
    for i, color in enumerate(("#6fb6e0", "#e0a06f", "#8fe0a0", "#e06f9a", "#c0a0f0", "#e0d46f", "#6fe0d4")):
        x = w * (0.57 + i * 0.05)
        body += rect(x, h * 0.095, w * 0.022, h * 0.045, color, rx=3, opacity=0.9) + rect(x, h * 0.215, w * 0.022, h * 0.055, color, rx=3, opacity=0.9)
    body += rect(0, fy - h * 0.14, w, h * 0.04, tint("#aab6ba", tod)) + rect(0, fy - h * 0.1, w, h * 0.1, tint("#46555b", tod))
    for i in range(5):
        x = w * (0.08 + i * 0.2)
        body += path(f"M{x:.0f},{fy - h * 0.14:.0f} l{w * 0.012:.0f},-{h * 0.07:.0f} h{w * 0.01:.0f} l{w * 0.012:.0f},{h * 0.07:.0f} Z", "#cfe6ee", opacity=0.55)
        body += rect(x + w * 0.05, fy - h * 0.19, w * 0.045, h * 0.05, "#2b3a40", rx=4) + rect(x + w * 0.056, fy - h * 0.184, w * 0.033, h * 0.032, "#7fc4ff", rx=3)
    return body


def library(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["library"], tod)
    colors = ("#a8474a", "#4a7a9a", "#d9b44a", "#5f8f6a", "#8a6fb0", "#c0764a", "#4f5a6a")
    for col in range(4):
        sx = w * (0.02 + col * 0.25)
        body += rect(sx, h * 0.05, w * 0.2, fy - h * 0.05, tint("#4a3626", tod), rx=4)
        for row in range(5):
            ry = h * 0.07 + row * (fy - h * 0.1) / 5
            body += rect(sx + 6, ry + (fy - h * 0.1) / 5 - 8, w * 0.2 - 12, 8, tint("#6b5038", tod))
            x = sx + 10
            while x < sx + w * 0.2 - 22:
                bw, bh = rng.uniform(10, 20), rng.uniform(0.6, 0.95) * ((fy - h * 0.1) / 5 - 16)
                body += rect(x, ry + (fy - h * 0.1) / 5 - 8 - bh, bw, bh, tint(rng.choice(colors), tod), rx=1)
                x += bw + 2
    body += rect(w * 0.46, fy - h * 0.2, 12, h * 0.2, "#8a6a4a") + rect(w * 0.54, fy - h * 0.2, 12, h * 0.2, "#8a6a4a")
    return body


def store(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["store"], tod)
    body += rect(w * 0.3, h * 0.05, w * 0.4, h * 0.08, "#c0463f", rx=10) + rect(w * 0.32, h * 0.065, w * 0.36, h * 0.05, "#f4efe6", rx=6, opacity=0.9)
    colors = ("#e0554a", "#e0b04a", "#6fae5a", "#4a8ac0", "#c06fa0", "#f4efe6")
    for shelf in range(3):
        y = h * (0.22 + shelf * 0.14)
        body += rect(0, y + h * 0.1, w, 8, tint("#8a8f98", tod))
        x = w * 0.02
        while x < w * 0.98:
            bw, bh = rng.uniform(28, 52), rng.uniform(0.04, 0.095) * h
            body += rect(x, y + h * 0.1 - bh, bw, bh, tint(rng.choice(colors), tod), rx=4)
            x += bw + rng.uniform(4, 12)
    body += rect(0, fy - h * 0.05, w, h * 0.05, tint("#2f3338", tod))
    return body


def gym(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["gym"], tod)
    body += rect(w * 0.05, h * 0.1, w * 0.4, h * 0.3, "#9fb6c8", opacity=0.45, rx=6, stroke="#cfd8e0", stroke_width=5)
    body += rect(w * 0.55, h * 0.12, w * 0.4, h * 0.012, "#c85a54") + rect(w * 0.55, h * 0.2, w * 0.4, h * 0.012, "#c85a54")
    for i in range(7):
        x = w * (0.57 + i * 0.055)
        body += rect(x, h * 0.13, w * 0.012, h * 0.06, "#2b2f36") + circle(x + w * 0.006, h * 0.125, h * 0.022, "#2b2f36") + rect(x, h * 0.21, w * 0.012, h * 0.06, "#2b2f36")
    body += rect(w * 0.55, fy - h * 0.18, w * 0.4, h * 0.02, "#8a8f98") + rect(w * 0.57, fy - h * 0.18, 10, h * 0.18, "#8a8f98") + rect(w * 0.91, fy - h * 0.18, 10, h * 0.18, "#8a8f98")
    body += rect(w * 0.51, fy - h * 0.2, w * 0.48, 10, "#2b2f36", rx=5) + circle(w * 0.52, fy - h * 0.2 + 5, h * 0.045, "#2b2f36") + circle(w * 0.98, fy - h * 0.2 + 5, h * 0.045, "#2b2f36")
    for i in range(6):
        body += rect(i * w / 6, fy, 4, h - fy, tint("#2a2c30", tod))
    return body


def station(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _sky(cv, w, h, tod, rng, 0.5)
    body += rect(0, h * 0.34, w, h * 0.2, tint("#4a5360", tod))  # train
    for i in range(7):
        body += rect(w * (0.03 + i * 0.14), h * 0.38, w * 0.1, h * 0.08, tint("#bcd0e0", tod), rx=6)
    body += rect(0, h * 0.5, w, h * 0.04, tint("#c0463f", tod))
    body += rect(0, h * 0.54, w, fy - h * 0.54, tint("#2f343b", tod))  # tracks bed
    for i in range(9):
        body += rect(i * w / 8 - 20, h * 0.6, 40, h * 0.012, tint("#6a5a48", tod))
    body += rect(0, fy - h * 0.02, w, h * 0.03, "#e0b94a") + rect(0, fy + h * 0.01, w, h - fy, tint("#555c66", tod))
    for x in (0.2, 0.78):
        body += rect(w * x, 0, w * 0.035, fy, tint("#3a4048", tod))
    body += circle(w * 0.2 + w * 0.0175, h * 0.12, h * 0.05, "#f4efe6", stroke="#2b2f36", stroke_width=5)
    return body


def rooftop(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _sky(cv, w, h, tod, rng, 0.8)
    x = 0.0
    while x < w:
        bw, bh = rng.uniform(70, 150), rng.uniform(0.15, 0.4) * h
        body += rect(x, fy - h * 0.1 - bh, bw, bh + h * 0.1, tint(rng.choice(("#46566a", "#3c4a5c", "#52627a")), tod))
        if tod != "day":
            for wy in range(int(fy - h * 0.08 - bh), int(fy - h * 0.12), 36):
                for wx in range(int(x + 10), int(x + bw - 14), 26):
                    if rng.random() < 0.4:
                        body += rect(wx, wy, 12, 16, "#ffd98a", opacity=0.8)
        x += bw + rng.uniform(-10, 14)
    body += rect(0, fy - h * 0.06, w, h * 0.08, tint("#6a727c", tod)) + rect(0, fy + h * 0.02, w, h - fy, tint("#4a4f57", tod))
    body += rect(w * 0.82, fy - h * 0.46, 8, h * 0.4, tint("#2b2f36", tod)) + circle(w * 0.82 + 4, fy - h * 0.46, 10, "#d64545")
    return body


def arctic(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _sky(cv, w, h, tod, rng, 0.7)
    for i, (bx, bh) in enumerate(((0.1, 0.34), (0.35, 0.44), (0.62, 0.3), (0.86, 0.38))):
        px = w * bx
        body += el_poly([f"{px - w * 0.14:.0f},{fy:.0f}", f"{px:.0f},{fy - h * bh:.0f}", f"{px + w * 0.14:.0f},{fy:.0f}"], tint("#b8cde0", tod))
        body += el_poly([f"{px - w * 0.04:.0f},{fy - h * bh * 0.72:.0f}", f"{px:.0f},{fy - h * bh:.0f}", f"{px + w * 0.04:.0f},{fy - h * bh * 0.72:.0f}"], tint("#f4f8fc", tod))
    body += rect(0, fy - h * 0.02, w, h - fy + h * 0.02, cv.linear([(0, tint("#eaf2f8", tod)), (1, tint("#b9cde0", tod))]))
    for i in range(5):
        body += ellipse(w * (0.1 + i * 0.2), fy + h * (0.05 + (i % 2) * 0.05), w * 0.12, h * 0.012, tint("#a9bfd6", tod), opacity=0.6)
    return body


BACKGROUNDS.update({"laboratory": laboratory, "library": library, "store": store, "gym": gym,
                    "station": station, "rooftop": rooftop, "arctic": arctic})
OUTDOOR = OUTDOOR + ("station", "rooftop", "arctic")
WINDOWS["laboratory"] = (0.08, 0.12, 0.2, 0.16)


def _polyo(pts: list[str], fill: str, opacity: float = 1.0) -> str:
    return el("polygon", points=" ".join(pts), fill=fill, opacity=opacity)


_PALETTES.update({
    "bathroom": dict(wall="#7ea6b0", floor="#d0d6da", trim="#6a909a"),
    "garage": dict(wall="#6a6f76", floor="#3a3c40", trim="#585d64"),
    "museum": dict(wall="#a39078", floor="#5b4b3c", trim="#85735c"),
    "airport": dict(wall="#8fa3b5", floor="#4b5058", trim="#76889a"),
})


def bathroom(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["bathroom"], tod)
    for gx in range(0, int(w), 90):  # wall tiles
        body += rect(gx, 0, 2, fy, tint("#5d8a95", tod), opacity=0.5)
    for gy in range(0, int(fy), 90):
        body += rect(0, gy, w, 2, tint("#5d8a95", tod), opacity=0.5)
    body += rect(w * 0.12, h * 0.12, w * 0.14, h * 0.26, tint("#dfe9ee", tod), rx=10, stroke="#8aa0a8", stroke_width=6)  # mirror
    body += rect(w * 0.05, fy - h * 0.2, w * 0.28, h * 0.04, tint("#f2f5f7", tod), rx=8) + rect(w * 0.1, fy - h * 0.16, w * 0.04, h * 0.16, tint("#e4e9ec", tod))  # sink
    body += rect(w * 0.64, fy - h * 0.22, w * 0.3, h * 0.2, tint("#f2f5f7", tod), rx=40) + rect(w * 0.66, fy - h * 0.26, w * 0.26, h * 0.05, tint("#e4e9ec", tod), rx=10)  # tub
    body += rect(w * 0.72, h * 0.08, w * 0.012, fy - h * 0.34, tint("#9aa7ae", tod)) + ellipse(w * 0.726, h * 0.08, w * 0.03, h * 0.012, tint("#9aa7ae", tod))
    return body


def garage(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["garage"], tod)
    for i in range(7):  # roller door panels
        body += rect(w * 0.3, h * (0.08 + i * 0.07), w * 0.4, h * 0.062, tint("#9aa1aa", tod), rx=3)
    body += rect(w * 0.03, h * 0.14, w * 0.2, h * 0.28, tint("#8a6a48", tod), stroke="#5e4630", stroke_width=5)  # tool board
    for i in range(6):
        body += rect(w * (0.045 + i * 0.03), h * 0.18, 10, h * 0.14, tint(rng.choice(("#c0463f", "#d9b44a", "#8a8f98")), tod), rx=3)
    body += rect(w * 0.76, fy - h * 0.2, w * 0.2, h * 0.2, tint("#4a4f57", tod), rx=4) + rect(w * 0.78, fy - h * 0.16, w * 0.16, h * 0.02, tint("#2b2f36", tod))
    body += rect(0, fy, w, h * 0.012, tint("#d9b44a", tod), opacity=0.6)
    return body


def stadium(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _sky(cv, w, h, tod, rng, 0.45)
    cols = ("#c0463f", "#4a7ac0", "#e0b04a", "#f4efe6", "#5f9a6a")
    for row in range(4):  # stands full of fans
        y = h * (0.28 + row * 0.07)
        body += rect(0, y, w, h * 0.07, tint("#4a4f5a" if row % 2 else "#3f444e", tod))
        x = 4.0
        while x < w:
            body += circle(x, y + h * 0.028, 9, tint(rng.choice(cols), tod)) + rect(x - 8, y + h * 0.038, 16, 14, tint(rng.choice(cols), tod), rx=4)
            x += rng.uniform(22, 34)
    body += rect(0, h * 0.56, w, fy - h * 0.56, tint("#3f8a4a", tod))
    for i in range(10):
        body += rect(i * w / 10, h * 0.56, w / 20, fy - h * 0.56, tint("#47965a", tod), opacity=0.6)
    body += rect(0, fy, w, h - fy, cv.linear([(0, tint("#3f8a4a", tod)), (1, darken(tint("#3f8a4a", tod), 0.25))]))
    body += rect(w * 0.1, fy + h * 0.06, w * 0.8, 6, "#f4efe6", opacity=0.8)
    for lx in (0.08, 0.92):  # floodlight masts
        body += rect(w * lx - 6, h * 0.1, 12, h * 0.46, tint("#2b2f36", tod)) + rect(w * lx - 40, h * 0.06, 80, h * 0.06, "#fff7c8", rx=6, opacity=0.9)
    return body


def airport(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["airport"], tod)
    body += rect(w * 0.04, h * 0.1, w * 0.92, h * 0.4, tint("#9fc0d8" if tod == "day" else "#25375e", tod), stroke="#d9dde2", stroke_width=8)
    for gx in range(1, 6):
        body += rect(w * (0.04 + gx * 0.1533), h * 0.1, 6, h * 0.4, "#d9dde2")
    body += el_poly([f"{w * 0.3:.0f},{h * 0.44:.0f}", f"{w * 0.56:.0f},{h * 0.36:.0f}", f"{w * 0.6:.0f},{h * 0.39:.0f}", f"{w * 0.34:.0f},{h * 0.46:.0f}"], tint("#eceff4", tod))  # plane outside
    body += rect(w * 0.38, h * 0.025, w * 0.24, h * 0.05, tint("#1f2a3a", tod), rx=6)  # departures board
    for i in range(3):
        body += rect(w * 0.4, h * (0.035 + i * 0.013), w * (0.12 + 0.03 * (i % 2)), 5, "#f3c11e")
    body += rect(w * 0.7, fy - h * 0.06, w * 0.25, h * 0.06, tint("#3a4048", tod), rx=6)  # bench row
    return body


def museum(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["museum"], tod)
    for i, (x, fw, fh, col) in enumerate(((0.06, 0.16, 0.26, "#3f5f7a"), (0.3, 0.12, 0.2, "#9a5a3a"), (0.62, 0.18, 0.28, "#4a6f4a"), (0.85, 0.1, 0.22, "#7a4a6a"))):
        body += rect(w * x, h * 0.12, w * fw, h * fh, tint("#c9a64a", tod), rx=3) + rect(w * x + 10, h * 0.12 + 10, w * fw - 20, h * fh - 20, tint(col, tod))
    body += rect(w * 0.47, fy - h * 0.2, w * 0.06, h * 0.2, tint("#d9d4c8", tod)) + rect(w * 0.45, fy - h * 0.22, w * 0.1, h * 0.03, tint("#c4beb0", tod), rx=3)  # pedestal
    body += ellipse(w * 0.5, fy - h * 0.3, w * 0.04, h * 0.07, tint("#cfc9bb", tod))
    body += rect(0, fy + h * 0.1, w, 4, tint("#3d3228", tod), opacity=0.5)
    return body


def farm(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _sky(cv, w, h, tod, rng, 0.7)
    body += path(f"M0,{h * 0.62:.0f} Q{w * 0.25:.0f},{h * 0.5:.0f} {w * 0.5:.0f},{h * 0.62:.0f} T{w:.0f},{h * 0.6:.0f} L{w},{fy} L0,{fy} Z", tint("#6fa05a", tod))
    bx = w * 0.7  # barn
    body += rect(bx, fy - h * 0.3, w * 0.2, h * 0.3, tint("#b0463f", tod)) + el_poly([f"{bx - 14:.0f},{fy - h * 0.3:.0f}", f"{bx + w * 0.1:.0f},{fy - h * 0.42:.0f}", f"{bx + w * 0.2 + 14:.0f},{fy - h * 0.3:.0f}"], tint("#7a2f2b", tod))
    body += rect(bx + w * 0.06, fy - h * 0.16, w * 0.08, h * 0.16, tint("#f4efe6", tod), stroke="#7a2f2b", stroke_width=4)
    body += rect(0, fy, w, h - fy, cv.linear([(0, tint("#8aa848", tod)), (1, darken(tint("#8aa848", tod), 0.3))]))
    for i in range(6):  # crop rows
        body += _polyo([f"{w * 0.1 + i * w * 0.03:.0f},{fy:.0f}", f"{w * 0.12 + i * w * 0.03:.0f},{fy:.0f}", f"{w * (0.3 + i * 0.12):.0f},{h:.0f}", f"{w * (0.27 + i * 0.12):.0f},{h:.0f}"], tint("#6a8a38", tod), opacity=0.6)
    for fx in range(0, int(w * 0.5), 60):
        body += rect(fx, fy - h * 0.06, 8, h * 0.06, tint("#8a6a48", tod))
    body += rect(0, fy - h * 0.045, w * 0.5, 6, tint("#8a6a48", tod))
    return body


def underwater(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    top, bot = {"day": ("#3a8fc0", "#0f4a78"), "dusk": ("#2a6a9a", "#0b3558"), "night": ("#0b2a4a", "#04101f")}[tod]
    body = rect(0, 0, w, h, cv.linear([(0, top), (1, bot)]))
    for i in range(6):  # light shafts
        x = w * (0.05 + i * 0.18)
        body += _polyo([f"{x:.0f},0", f"{x + w * 0.06:.0f},0", f"{x + w * 0.02:.0f},{fy:.0f}", f"{x - w * 0.12:.0f},{fy:.0f}"], "#bfe8ff", opacity=0.07)
    body += rect(0, fy, w, h - fy, cv.linear([(0, tint("#c8b27a", tod)), (1, darken(tint("#c8b27a", tod), 0.35))]))
    for i in range(9):  # seaweed and coral
        x = w * (0.04 + i * 0.115)
        hgt = rng.uniform(0.1, 0.26) * h
        body += path(f"M{x:.0f},{fy:.0f} q-22,{-hgt * 0.5:.0f} 0,{-hgt * 0.7:.0f} q22,{-hgt * 0.3:.0f} 0,{-hgt:.0f}", "none", stroke=tint(rng.choice(("#3f9a5a", "#d9604a", "#9a5ad9")), tod), stroke_width=14, stroke_linecap="round")
    return body


BACKGROUNDS.update({"bathroom": bathroom, "garage": garage, "stadium": stadium, "airport": airport,
                    "museum": museum, "farm": farm, "underwater": underwater})
OUTDOOR = OUTDOOR + ("stadium", "farm", "underwater")
WINDOWS["bathroom"] = (0.40, 0.14, 0.14, 0.22)


_PALETTES.update({
    "courtroom": dict(wall="#8a6a48", floor="#5a4330", trim="#6b4f33"),
    "bank": dict(wall="#b9b09a", floor="#7d756a", trim="#8e8573"),
    "casino": dict(wall="#5a1f2b", floor="#2f1a4a", trim="#3b1220"),
    "haunted_house": dict(wall="#3b3a4f", floor="#262532", trim="#2d2c3c"),
    "spaceship": dict(wall="#7f8da0", floor="#3d4552", trim="#657183"),
    "wedding": dict(wall="#e6dccb", floor="#c9b79c", trim="#cdbfa8"),
})


def courtroom(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["courtroom"], tod)
    for i in range(6):  # wall panelling
        body += rect(w * (0.03 + i * 0.16), h * 0.06, w * 0.14, fy - h * 0.12, tint("#7a5c3c", tod), rx=4, stroke=tint("#5a432c", tod), stroke_width=4)
    body += rect(w * 0.36, fy - h * 0.3, w * 0.28, h * 0.3, tint("#5a3d24", tod), rx=4) + rect(w * 0.34, fy - h * 0.32, w * 0.32, h * 0.04, tint("#7a5230", tod))  # judge's bench
    body += rect(w * 0.47, h * 0.14, w * 0.06, h * 0.1, tint("#d9a02b", tod), rx=3) + rect(w * 0.49, h * 0.24, w * 0.02, h * 0.1, tint("#d9a02b", tod))  # scales
    body += rect(w * 0.44, h * 0.3, w * 0.12, 6, tint("#d9a02b", tod)) + circle(w * 0.445, h * 0.33, h * 0.025, tint("#d9a02b", tod)) + circle(w * 0.555, h * 0.33, h * 0.025, tint("#d9a02b", tod))
    body += rect(w * 0.06, fy - h * 0.14, w * 0.2, h * 0.14, tint("#6b4a2b", tod), rx=4) + rect(w * 0.74, fy - h * 0.14, w * 0.2, h * 0.14, tint("#6b4a2b", tod), rx=4)
    return body


def bank(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["bank"], tod)
    for i in range(5):  # marble columns
        x = w * (0.05 + i * 0.22)
        body += rect(x, h * 0.04, w * 0.05, fy - h * 0.04, tint("#e6e0d2", tod)) + rect(x - 8, h * 0.04, w * 0.05 + 16, h * 0.03, tint("#d5cebd", tod))
    body += rect(w * 0.3, fy - h * 0.22, w * 0.4, h * 0.22, tint("#4f5a4a", tod), rx=4)  # teller counter
    for gx in range(int(w * 0.3), int(w * 0.7), 36):
        body += rect(gx, fy - h * 0.46, 4, h * 0.24, tint("#c9a64a", tod))
    body += rect(w * 0.3, fy - h * 0.46, w * 0.4, 6, tint("#c9a64a", tod))
    body += circle(w * 0.84, h * 0.3, h * 0.12, tint("#8a919c", tod), stroke=tint("#5d636c", tod), stroke_width=10) + circle(w * 0.84, h * 0.3, h * 0.04, tint("#c9ced6", tod))  # vault door
    return body


def casino(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["casino"], tod)
    for i in range(14):  # carpet pattern and neon
        body += circle(w * (0.04 + i * 0.075), fy + h * 0.07 + (i % 2) * h * 0.04, 12, "#5b2f86", opacity=0.6)
    for i, col in enumerate(("#ff3b6b", "#ffd23b", "#3bd1ff", "#7bff6b")):
        body += rect(w * 0.06 + i * w * 0.24, h * 0.1, w * 0.18, h * 0.04, col, rx=18, opacity=0.9) + rect(w * 0.06 + i * w * 0.24 - 6, h * 0.1 - 6, w * 0.18 + 12, h * 0.04 + 12, col, rx=22, opacity=0.18)
    for i in range(3):  # slot machines
        x = w * (0.1 + i * 0.1)
        body += rect(x, fy - h * 0.34, w * 0.08, h * 0.34, tint("#c0463f", tod), rx=10) + rect(x + 10, fy - h * 0.29, w * 0.08 - 20, h * 0.12, tint("#f4efe6", tod), rx=4)
        body += "".join(rect(x + 14 + k * (w * 0.08 - 28) / 3, fy - h * 0.27, (w * 0.08 - 28) / 3 - 4, h * 0.08, rng.choice(("#d9a02b", "#c0463f", "#3b8be0")), rx=3) for k in range(3))
    body += ellipse(w * 0.74, fy - h * 0.08, w * 0.2, h * 0.07, tint("#1f6b3a", tod), stroke=tint("#5d4630", tod), stroke_width=10)  # table
    return body


def haunted_house(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["haunted_house"], tod)
    body += rect(w * 0.1, h * 0.1, w * 0.16, h * 0.3, "#0f1224", rx=6, stroke="#4a4660", stroke_width=8) + circle(w * 0.18, h * 0.2, h * 0.05, "#f1efd8", opacity=0.9)  # window and moon
    body += rect(w * 0.5, h * 0.14, w * 0.12, h * 0.2, tint("#4a3f2b", tod), stroke="#7a6a48", stroke_width=6)  # portrait
    body += ellipse(w * 0.56, h * 0.24, w * 0.025, h * 0.045, "#8a8f98")
    for i in range(6):  # cobwebs
        body += line(0, 0, w * 0.1 * (i + 1) / 3, h * 0.18 * (1 - i * 0.12), "#c9ced6", 1.6, opacity=0.5)
    body += rect(w * 0.82, fy - h * 0.34, 14, h * 0.34, "#5a432c") + rect(w * 0.76, fy - h * 0.34, 14, h * 0.34, "#5a432c") + rect(w * 0.74, fy - h * 0.36, w * 0.14, 10, "#6b4f33")  # candle stand
    body += circle(w * 0.81, fy - h * 0.39, 12, "#ffb02e", opacity=0.9) + circle(w * 0.81, fy - h * 0.39, 28, "#ffb02e", opacity=0.18)
    return body


def spaceship(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["spaceship"], tod)
    body += rect(w * 0.2, h * 0.08, w * 0.6, h * 0.34, "#060a1c", rx=h * 0.06, stroke="#3d4552", stroke_width=14)  # viewport
    for _ in range(60):
        body += circle(rng.uniform(w * 0.21, w * 0.79), rng.uniform(h * 0.09, h * 0.41), rng.choice((1.2, 1.8, 2.5)), "#f1efd8", opacity=rng.uniform(0.4, 1))
    body += circle(w * 0.68, h * 0.28, h * 0.09, "#4a7ac0") + circle(w * 0.66, h * 0.26, h * 0.04, "#6fa2d4", opacity=0.6)  # planet
    body += rect(0, fy - h * 0.2, w * 0.15, h * 0.2, "#4a5666") + rect(w * 0.85, fy - h * 0.2, w * 0.15, h * 0.2, "#4a5666")  # consoles
    for i, col in enumerate(("#4fd6c4", "#f6d233", "#e8483c", "#4fd6c4", "#f6d233")):
        body += circle(w * 0.02 + i * w * 0.025, fy - h * 0.15, 6, col) + circle(w * 0.87 + i * w * 0.025, fy - h * 0.15, 6, col)
    return body


def moon(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = rect(0, 0, w, h, "#04060f")
    for _ in range(90):
        body += circle(rng.uniform(0, w), rng.uniform(0, fy), rng.choice((1.1, 1.8, 2.6)), "#f1efd8", opacity=rng.uniform(0.4, 1))
    body += circle(w * 0.78, h * 0.2, h * 0.12, "#4a7ac0") + circle(w * 0.75, h * 0.17, h * 0.05, "#6fa2d4", opacity=0.55) + circle(w * 0.81, h * 0.24, h * 0.04, "#3f9a5a", opacity=0.7)  # Earth
    body += path(f"M0,{fy:.0f} Q{w * 0.2:.0f},{fy - h * 0.1:.0f} {w * 0.4:.0f},{fy - h * 0.03:.0f} T{w:.0f},{fy - h * 0.05:.0f} L{w},{h} L0,{h} Z", "#8a8f98")
    body += rect(0, fy, w, h - fy, cv.linear([(0, "#a8adb5"), (1, "#5d636c")]))
    for _ in range(9):  # craters
        cx, cy = rng.uniform(0, w), rng.uniform(fy + h * 0.02, h * 0.98)
        body += ellipse(cx, cy, rng.uniform(30, 90), rng.uniform(8, 20), "#6f757e", opacity=0.8)
    return body


def wedding(cv: Canvas, w: int, h: int, tod: str, rng: random.Random) -> str:
    fy = h * FLOOR
    body = _room(cv, w, h, _PALETTES["wedding"], tod)
    body += path(f"M{w * 0.38:.0f},{fy:.0f} L{w * 0.38:.0f},{h * 0.2:.0f} Q{w * 0.5:.0f},{h * 0.04:.0f} {w * 0.62:.0f},{h * 0.2:.0f} L{w * 0.62:.0f},{fy:.0f}", "none", stroke=tint("#f4efe6", tod), stroke_width=22)  # arch
    for i in range(14):
        a = i / 13
        body += circle(w * 0.38 + a * w * 0.24 + 0, h * (0.2 - 0.14 * math.sin(math.pi * a) * 0.9), 14, rng.choice(("#e8588f", "#f6a3c0", "#ffffff", "#6fb27a")))
    body += rect(w * 0.44, fy, w * 0.12, h - fy, tint("#c0463f", tod), opacity=0.85)  # aisle runner
    for side in (0.08, 0.76):
        for k in range(3):
            body += rect(w * side + k * w * 0.07, fy - h * 0.1, w * 0.06, h * 0.1, tint("#f4efe6", tod), rx=4) + circle(w * side + k * w * 0.07 + w * 0.03, fy - h * 0.12, 11, "#e8588f")
    body += "".join(circle(w * (0.05 + i * 0.09), h * 0.08 + (i % 2) * 14, 9, rng.choice(("#f6d233", "#e8588f", "#6fb27a"))) for i in range(11)) + line(0, h * 0.09, w, h * 0.09, "#cdbfa8", 3)
    return body


BACKGROUNDS.update({"courtroom": courtroom, "bank": bank, "casino": casino, "haunted_house": haunted_house,
                    "spaceship": spaceship, "moon": moon, "wedding": wedding})
OUTDOOR = OUTDOOR + ("moon",)
