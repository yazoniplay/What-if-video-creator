"""Code-drawn backgrounds. Each returns SVG for a W x H frame.

All settings share one convention: the floor starts at FLOOR * H and
characters stand on a ground line just below it.
"""

from __future__ import annotations

import random
from typing import Callable

from whatif.render.svg import (
    Canvas, circle, darken, ellipse, group, lighten, line, mix, path, rect,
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
    body += line(w * 0.5, h * 0.17, w * 0.5, h * 0.14, "#2b2f36", 3) + line(
        w * 0.5, h * 0.17, w * 0.52, h * 0.18, "#2b2f36", 3)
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
    body += path(
        f"M{w * 0.91:.1f},{fy - h * 0.34:.1f} l{w * 0.007:.1f},-{h * 0.025:.1f} l{w * 0.007:.1f},{h * 0.04:.1f} "
        f"l{w * 0.007:.1f},-{h * 0.02:.1f} l{w * 0.012:.1f},0",
        "none", stroke="#7fe3a3", stroke_width=3, stroke_linejoin="round")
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
    body += circle(w * 0.68, h * 0.17, h * 0.04, "#e9ecef") + line(w * 0.68, h * 0.17, w * 0.68, h * 0.145, "#2b2f36", 3)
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
