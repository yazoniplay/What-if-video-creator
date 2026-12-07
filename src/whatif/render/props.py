"""Code-drawn props. Every prop is drawn standing on a floor point (x, y) at
scale s, and takes the time t (seconds) so it can move: flames flicker, swings
swing, flags wave. Sizes are in pixels for a 1080-high frame at s = 1."""

from __future__ import annotations

import math
from typing import Callable

from whatif.render.svg import circle, darken, el, ellipse, group, lighten, line, path, rect

WOOD, WOOD_D = "#a98a62", "#7d6244"
METAL = "#8a8f98"
Prop = Callable[[float, float, float, float], str]


def _poly(points: list[tuple[float, float]], fill: str, **kw: object) -> str:
    return el("polygon", points=" ".join(f"{x:.1f},{y:.1f}" for x, y in points), fill=fill, **kw)


def _flame(x: float, y: float, size: float, t: float, phase: float = 0.0) -> str:
    flick = 1.0 + 0.18 * math.sin(t * 11 + phase) + 0.1 * math.sin(t * 17 + phase * 2)
    sway = 2.5 * size / 12 * math.sin(t * 7 + phase)
    outer = path(f"M{x:.1f},{y - size * 1.9 * flick:.1f} Q{x + size * 0.9 + sway:.1f},{y - size * 0.5:.1f} {x:.1f},{y:.1f} "
                 f"Q{x - size * 0.9 + sway:.1f},{y - size * 0.5:.1f} {x:.1f},{y - size * 1.9 * flick:.1f} Z", "#ff9a2e")
    inner = ellipse(x, y - size * 0.45, size * 0.35, size * 0.6 * flick, "#ffe27a")
    return circle(x, y - size * 0.7, size * 2.6, "#ffb347", opacity=0.14) + outer + inner


def table(x, y, s, t):
    top = y - 130 * s
    return (rect(x - 170 * s, top, 340 * s, 22 * s, WOOD, rx=5 * s) + rect(x - 150 * s, top + 22 * s, 16 * s, 108 * s, WOOD_D)
            + rect(x + 134 * s, top + 22 * s, 16 * s, 108 * s, WOOD_D))


def cake(x, y, s, t):
    top = y - 130 * s
    out = table(x, y, s, t)
    out += rect(x - 80 * s, top - 62 * s, 160 * s, 62 * s, "#f3d9c8", rx=8 * s) + rect(x - 80 * s, top - 62 * s, 160 * s, 18 * s, "#e9758f", rx=8 * s)
    out += rect(x - 52 * s, top - 106 * s, 104 * s, 44 * s, "#f6e6d8", rx=8 * s) + rect(x - 52 * s, top - 106 * s, 104 * s, 14 * s, "#e9758f", rx=6 * s)
    for i, dx in enumerate((-30, 0, 30)):
        cx = x + dx * s
        out += rect(cx - 3 * s, top - 138 * s, 6 * s, 32 * s, ("#5aa0d8", "#f2c14e", "#7dc27d")[i])
        out += _flame(cx, top - 138 * s, 7 * s, t, i * 1.7)
    return out


def chair(x, y, s, t):
    return (rect(x - 45 * s, y - 75 * s, 90 * s, 12 * s, WOOD, rx=4 * s) + rect(x - 45 * s, y - 165 * s, 12 * s, 100 * s, WOOD_D)
            + rect(x - 45 * s, y - 63 * s, 10 * s, 63 * s, WOOD_D) + rect(x + 35 * s, y - 63 * s, 10 * s, 63 * s, WOOD_D))


def desk(x, y, s, t):
    top = y - 100 * s
    return (rect(x - 100 * s, top, 200 * s, 14 * s, "#b99a6e", rx=3 * s) + rect(x - 92 * s, top + 14 * s, 8 * s, 86 * s, "#3a3e44")
            + rect(x + 84 * s, top + 14 * s, 8 * s, 86 * s, "#3a3e44") + rect(x - 40 * s, top - 6 * s, 54 * s, 6 * s, "#d8d4c8")
            + rect(x + 40 * s, top - 10 * s, 28 * s, 10 * s, "#c85a54"))


def bed(x, y, s, t):
    return (rect(x - 190 * s, y - 150 * s, 24 * s, 150 * s, WOOD_D, rx=4 * s) + rect(x - 190 * s, y - 70 * s, 380 * s, 34 * s, WOOD, rx=5 * s)
            + rect(x - 176 * s, y - 112 * s, 352 * s, 46 * s, "#7a98c6", rx=14 * s) + rect(x - 168 * s, y - 128 * s, 90 * s, 28 * s, "#e8ecf2", rx=12 * s)
            + rect(x - 190 * s, y - 36 * s, 14 * s, 36 * s, WOOD_D) + rect(x + 176 * s, y - 36 * s, 14 * s, 36 * s, WOOD_D))


def crib(x, y, s, t):
    out = rect(x - 130 * s, y - 170 * s, 260 * s, 12 * s, WOOD) + rect(x - 130 * s, y - 60 * s, 260 * s, 12 * s, WOOD)
    for i in range(11):
        out += rect(x - 124 * s + i * 24.8 * s, y - 158 * s, 5 * s, 98 * s, WOOD_D)
    out += rect(x - 136 * s, y - 180 * s, 12 * s, 180 * s, WOOD) + rect(x + 124 * s, y - 180 * s, 12 * s, 180 * s, WOOD)
    return out + rect(x - 118 * s, y - 75 * s, 236 * s, 16 * s, "#bcd0ea", rx=6 * s)


def highchair(x, y, s, t):
    out = rect(x - 60 * s, y - 200 * s, 120 * s, 120 * s, "#6fb3a6", rx=10 * s) + rect(x - 70 * s, y - 130 * s, 140 * s, 14 * s, "#eceff2", rx=6 * s)
    for sign in (-1, 1):
        out += line(x + sign * 50 * s, y - 110 * s, x + sign * 85 * s, y, WOOD_D, 11 * s)
    return out + line(x - 60 * s, y - 55 * s, x + 60 * s, y - 55 * s, WOOD_D, 8 * s)


def tv(x, y, s, t):
    glow = ("#6fa8d8", "#d89a6f", "#7fd8a8")[int(t * 1.3) % 3]
    return (rect(x - 80 * s, y - 80 * s, 160 * s, 14 * s, "#2b2f36") + rect(x - 14 * s, y - 120 * s, 28 * s, 42 * s, "#2b2f36")
            + rect(x - 110 * s, y - 250 * s, 220 * s, 135 * s, "#20262c", rx=8 * s) + rect(x - 100 * s, y - 240 * s, 200 * s, 115 * s, glow, opacity=0.8 + 0.1 * math.sin(t * 9)))


def bookshelf(x, y, s, t):
    out = rect(x - 90 * s, y - 300 * s, 180 * s, 300 * s, WOOD_D, rx=4 * s)
    colors = ("#c85a54", "#5a82c8", "#e0b44e", "#6fae7a", "#8a6fb5")
    for row in range(4):
        by = y - 292 * s + row * 72 * s
        out += rect(x - 82 * s, by + 66 * s, 164 * s, 6 * s, WOOD)
        for i in range(8):
            out += rect(x - 80 * s + i * 20 * s, by + (14 + (i * 7) % 12) * s, 16 * s, (52 - (i * 7) % 12) * s, colors[(i + row) % 5])
    return out


def fridge(x, y, s, t):
    return (rect(x - 75 * s, y - 330 * s, 150 * s, 330 * s, "#dfe4ea", rx=10 * s) + rect(x - 75 * s, y - 215 * s, 150 * s, 5 * s, "#9aa1ab")
            + rect(x + 50 * s, y - 300 * s, 7 * s, 60 * s, "#9aa1ab", rx=3 * s) + rect(x + 50 * s, y - 195 * s, 7 * s, 60 * s, "#9aa1ab", rx=3 * s))


def stove(x, y, s, t):
    out = rect(x - 100 * s, y - 150 * s, 200 * s, 150 * s, "#c9ced6", rx=6 * s) + rect(x - 80 * s, y - 100 * s, 160 * s, 80 * s, "#3a3e44", rx=6 * s)
    out += ellipse(x - 45 * s, y - 154 * s, 30 * s, 6 * s, "#2b2f36") + ellipse(x + 45 * s, y - 154 * s, 30 * s, 6 * s, "#2b2f36")
    out += rect(x - 70 * s, y - 192 * s, 50 * s, 38 * s, "#8a8f98", rx=4 * s) + ellipse(x - 45 * s, y - 192 * s, 25 * s, 5 * s, "#a9aeb7")
    for i in range(3):
        out += circle(x - 40 * s + i * 10 * s, y - 214 * s - (t * 22 + i * 14) % 40 * s, (5 + i) * s, "#ffffff", opacity=0.35)
    return out


def door(x, y, s, t):
    return (rect(x - 80 * s, y - 310 * s, 160 * s, 310 * s, "#6b4a35", rx=6 * s) + rect(x - 60 * s, y - 280 * s, 120 * s, 110 * s, "#5a3d2b", rx=4 * s)
            + rect(x - 60 * s, y - 150 * s, 120 * s, 110 * s, "#5a3d2b", rx=4 * s) + circle(x + 55 * s, y - 150 * s, 8 * s, "#d9b44a"))


def tree(x, y, s, t):
    sway = 5 * s * math.sin(t * 0.9 + x)
    return (rect(x - 20 * s, y - 220 * s, 40 * s, 220 * s, "#6b4a35") + circle(x + sway, y - 300 * s, 100 * s, "#3f7a4a")
            + circle(x - 70 * s + sway, y - 250 * s, 70 * s, "#4a8a56") + circle(x + 72 * s + sway, y - 258 * s, 66 * s, "#35693f"))


def bush(x, y, s, t):
    return ellipse(x, y - 35 * s, 90 * s, 38 * s, "#3f7a4a") + ellipse(x - 50 * s, y - 28 * s, 56 * s, 30 * s, "#4a8a56") + ellipse(x + 55 * s, y - 28 * s, 56 * s, 30 * s, "#35693f")


def bench(x, y, s, t):
    return (rect(x - 120 * s, y - 100 * s, 240 * s, 14 * s, WOOD, rx=3 * s) + rect(x - 120 * s, y - 150 * s, 240 * s, 12 * s, WOOD, rx=3 * s)
            + rect(x - 106 * s, y - 86 * s, 10 * s, 86 * s, "#3a3e44") + rect(x + 96 * s, y - 86 * s, 10 * s, 86 * s, "#3a3e44"))


def swing(x, y, s, t):
    top = y - 300 * s
    angle = 0.35 * math.sin(t * 1.9)
    sx, sy = x + math.sin(angle) * 220 * s, top + math.cos(angle) * 220 * s
    out = line(x - 150 * s, y, x, top, "#6a7078", 10 * s) + line(x + 150 * s, y, x, top, "#6a7078", 10 * s) + line(x - 110 * s, top, x + 110 * s, top, "#6a7078", 10 * s)
    return out + line(sx - 40 * s, sy, x - 40 * s, top, "#2b2f36", 3 * s) + line(sx + 40 * s, sy, x + 40 * s, top, "#2b2f36", 3 * s) + rect(sx - 48 * s, sy, 96 * s, 12 * s, "#c85a54", rx=4 * s)


def slide(x, y, s, t):
    return (_poly([(x - 40 * s, y - 250 * s), (x + 10 * s, y - 250 * s), (x + 190 * s, y - 10 * s), (x + 150 * s, y - 4 * s)], "#d8a24a")
            + line(x - 90 * s, y, x - 30 * s, y - 250 * s, "#6a7078", 9 * s) + line(x - 30 * s, y, x - 10 * s, y - 250 * s, "#6a7078", 9 * s)
            + rect(x - 60 * s, y - 262 * s, 90 * s, 12 * s, "#c85a54"))


def ball(x, y, s, t):
    bounce = abs(math.sin(t * 3.2)) * 130 * s
    return ellipse(x, y, 36 * s * (1 - bounce / 600), 7 * s, "#000", opacity=0.25) + circle(x, y - 28 * s - bounce, 28 * s, "#e0554a") + path(
        f"M{x - 28 * s:.1f},{y - 28 * s - bounce:.1f} Q{x:.1f},{y - 8 * s - bounce:.1f} {x + 28 * s:.1f},{y - 28 * s - bounce:.1f}", "none", stroke="#fff", stroke_width=3 * s)


def balloons(x, y, s, t):
    out = ""
    for i, color in enumerate(("#e0554a", "#4a90d9", "#f2c14e")):
        bx = x + (i - 1) * 46 * s + 8 * s * math.sin(t * 1.3 + i)
        by = y - 380 * s - 14 * s * math.sin(t * 1.1 + i * 2)
        out += line(bx, by + 40 * s, x, y, "#d8d8d0", 2 * s) + ellipse(bx, by, 28 * s, 36 * s, color) + path(
            f"M{bx - 6 * s:.1f},{by + 36 * s:.1f} l6,10 l6,-10 Z", color)
    return out


def gift(x, y, s, t):
    return (rect(x - 50 * s, y - 70 * s, 100 * s, 70 * s, "#5a82c8", rx=4 * s) + rect(x - 8 * s, y - 70 * s, 16 * s, 70 * s, "#f2c14e")
            + rect(x - 50 * s, y - 40 * s, 100 * s, 12 * s, "#f2c14e") + ellipse(x - 14 * s, y - 80 * s, 16 * s, 10 * s, "#f2c14e") + ellipse(x + 14 * s, y - 80 * s, 16 * s, 10 * s, "#f2c14e"))


def campfire(x, y, s, t):
    return (circle(x, y - 40 * s, 170 * s, "#ff9a3a", opacity=0.10 + 0.03 * math.sin(t * 8)) + line(x - 50 * s, y - 8 * s, x + 40 * s, y - 30 * s, "#5a3d2b", 16 * s)
            + line(x + 50 * s, y - 8 * s, x - 40 * s, y - 30 * s, "#6b4a35", 16 * s) + _flame(x, y - 20 * s, 26 * s, t) + _flame(x + 20 * s, y - 20 * s, 15 * s, t, 2.0))


def tent(x, y, s, t):
    return _poly([(x - 150 * s, y), (x, y - 190 * s), (x + 150 * s, y)], "#d98a4a") + _poly([(x - 36 * s, y), (x, y - 100 * s), (x + 36 * s, y)], "#3a2a22")


def car(x, y, s, t):
    glass = "#9fb7cf"
    return (rect(x - 95 * s, y - 52 * s, 190 * s, 44 * s, "#b2453b", rx=10 * s) + rect(x - 57 * s, y - 84 * s, 104 * s, 40 * s, "#b2453b", rx=14 * s)
            + rect(x - 47 * s, y - 78 * s, 38 * s, 28 * s, glass, rx=5 * s) + rect(x - 3 * s, y - 78 * s, 38 * s, 28 * s, glass, rx=5 * s)
            + circle(x - 52 * s, y - 8 * s, 17 * s, "#17191d") + circle(x + 52 * s, y - 8 * s, 17 * s, "#17191d"))


def house(x, y, s, t):
    return (rect(x - 160 * s, y - 200 * s, 320 * s, 200 * s, "#d9c7a8") + _poly([(x - 185 * s, y - 200 * s), (x, y - 330 * s), (x + 185 * s, y - 200 * s)], "#a24a3f")
            + rect(x - 28 * s, y - 120 * s, 56 * s, 120 * s, "#6b4a35") + rect(x - 120 * s, y - 150 * s, 62 * s, 56 * s, "#9eb2d0") + rect(x + 58 * s, y - 150 * s, 62 * s, 56 * s, "#9eb2d0"))


def fence(x, y, s, t):
    out = rect(x - 220 * s, y - 80 * s, 440 * s, 10 * s, WOOD_D) + rect(x - 220 * s, y - 40 * s, 440 * s, 10 * s, WOOD_D)
    for i in range(11):
        out += rect(x - 218 * s + i * 40 * s, y - 100 * s, 22 * s, 100 * s, "#e4dccb")
    return out


def traffic_light(x, y, s, t):
    phase = int(t / 2.5) % 3
    out = rect(x - 6 * s, y - 280 * s, 12 * s, 280 * s, "#2b2f36") + rect(x - 28 * s, y - 360 * s, 56 * s, 130 * s, "#20262c", rx=8 * s)
    for i, color in enumerate(("#e0554a", "#f2c14e", "#4fbf6f")):
        out += circle(x, y - 330 * s + i * 40 * s, 15 * s, color, opacity=1.0 if i == phase else 0.18)
    return out


def computer(x, y, s, t):
    return (rect(x - 120 * s, y - 100 * s, 240 * s, 14 * s, "#8a8f98") + rect(x - 110 * s, y - 100 * s, 10 * s, 100 * s, "#4a5059") + rect(x + 100 * s, y - 100 * s, 10 * s, 100 * s, "#4a5059")
            + rect(x - 70 * s, y - 190 * s, 140 * s, 90 * s, "#20262c", rx=5 * s) + rect(x - 62 * s, y - 182 * s, 124 * s, 74 * s, "#6fa8c9")
            + rect(x - 10 * s, y - 112 * s, 20 * s, 12 * s, "#20262c") + rect(x - 40 * s + (t * 40) % 60 * s, y - 160 * s, 6 * s, 3 * s, "#ffffff"))


def lockers(x, y, s, t):
    out = ""
    for i in range(4):
        lx = x - 160 * s + i * 82 * s
        out += rect(lx, y - 300 * s, 76 * s, 300 * s, ("#4f7c9a", "#4a7390")[i % 2], rx=3 * s) + rect(lx + 52 * s, y - 170 * s, 8 * s, 28 * s, "#d8dde4", rx=3 * s)
        out += rect(lx + 14 * s, y - 280 * s, 48 * s, 8 * s, "#2f4f66")
    return out


def flag(x, y, s, t):
    out = rect(x - 4 * s, y - 360 * s, 8 * s, 360 * s, "#8a8f98") + circle(x, y - 364 * s, 7 * s, "#d9b44a")
    top, wave = y - 350 * s, 10 * s * math.sin(t * 3)
    return out + path(f"M{x + 4 * s:.1f},{top:.1f} Q{x + 50 * s:.1f},{top - wave:.1f} {x + 100 * s:.1f},{top:.1f} V{top + 60 * s:.1f} "
                      f"Q{x + 50 * s:.1f},{top + 60 * s - wave:.1f} {x + 4 * s:.1f},{top + 60 * s:.1f} Z", "#c85a54")


def plant(x, y, s, t):
    out = _poly([(x - 34 * s, y - 60 * s), (x + 34 * s, y - 60 * s), (x + 24 * s, y), (x - 24 * s, y)], "#b86a4a")
    for i, ang in enumerate((-50, -20, 10, 40)):
        a = math.radians(ang + 3 * math.sin(t + i))
        out += path(f"M{x:.1f},{y - 60 * s:.1f} Q{x + math.sin(a) * 60 * s:.1f},{y - 130 * s:.1f} {x + math.sin(a) * 90 * s:.1f},{y - 150 * s + abs(ang) * s:.1f}", "none", stroke="#4a8a56", stroke_width=14 * s, stroke_linecap="round")
    return out


def lamp(x, y, s, t):
    return (circle(x, y - 280 * s, 120 * s, "#ffe7a0", opacity=0.14) + rect(x - 4 * s, y - 280 * s, 8 * s, 280 * s, "#2b2f36")
            + _poly([(x - 50 * s, y - 280 * s), (x + 50 * s, y - 280 * s), (x + 30 * s, y - 340 * s), (x - 30 * s, y - 340 * s)], "#e9c46a") + ellipse(x, y, 40 * s, 8 * s, "#2b2f36"))


def blocks(x, y, s, t):
    out = ""
    for i, (color, letter) in enumerate((("#c85a54", "A"), ("#5a82c8", "B"), ("#6fae7a", "C"))):
        bx = x + (i - 1) * 60 * s
        out += rect(bx - 28 * s, y - 56 * s, 56 * s, 56 * s, "#e8d3a8", stroke=color, stroke_width=4 * s, rx=3 * s)
        out += el("text", letter, x=bx, y=y - 18 * s, font_size=34 * s, font_family="Poppins, DejaVu Sans, sans-serif", font_weight="700", text_anchor="middle", fill=color)
    return out + rect(x - 28 * s, y - 112 * s, 56 * s, 56 * s, "#e8d3a8", stroke="#f2c14e", stroke_width=4 * s, rx=3 * s)


def trophy(x, y, s, t):
    return (rect(x - 40 * s, y - 40 * s, 80 * s, 40 * s, "#6b4a35") + rect(x - 8 * s, y - 100 * s, 16 * s, 62 * s, "#d9b44a")
            + path(f"M{x - 50 * s:.1f},{y - 190 * s:.1f} H{x + 50 * s:.1f} Q{x + 50 * s:.1f},{y - 100 * s:.1f} {x:.1f},{y - 100 * s:.1f} Q{x - 50 * s:.1f},{y - 100 * s:.1f} {x - 50 * s:.1f},{y - 190 * s:.1f} Z", "#e6c34f"))


def podium(x, y, s, t):
    return _poly([(x - 70 * s, y - 200 * s), (x + 70 * s, y - 200 * s), (x + 55 * s, y), (x - 55 * s, y)], "#7d6244") + rect(x - 80 * s, y - 214 * s, 160 * s, 18 * s, "#a98a62", rx=4 * s)


def umbrella(x, y, s, t):
    return (line(x, y, x, y - 260 * s, "#2b2f36", 6 * s) + path(f"M{x - 130 * s:.1f},{y - 250 * s:.1f} Q{x:.1f},{y - 400 * s:.1f} {x + 130 * s:.1f},{y - 250 * s:.1f} Z", "#c85a54"))


def _clock_face(x: float, y: float, r: float, t: float, speed: float = 1.0, face: str = "#fbfaf4", rim: str = "#2b2f36") -> str:
    out = circle(x, y, r, face, stroke=rim, stroke_width=max(2.0, r * 0.09))
    for i in range(12):
        a = math.tau * i / 12
        inner = r * (0.74 if i % 3 == 0 else 0.84)
        out += line(x + math.sin(a) * inner, y - math.cos(a) * inner, x + math.sin(a) * r * 0.92, y - math.cos(a) * r * 0.92,
                    rim, max(1.5, r * 0.04))
    minute, hour = math.tau * (t * speed / 12.0), math.tau * (t * speed / 144.0)  # a minute hand sweep every 12 s
    out += line(x, y, x + math.sin(hour) * r * 0.5, y - math.cos(hour) * r * 0.5, rim, max(3.0, r * 0.1))
    out += line(x, y, x + math.sin(minute) * r * 0.78, y - math.cos(minute) * r * 0.78, rim, max(2.0, r * 0.065))
    return out + circle(x, y, r * 0.07, "#d64545")


def wall_clock(x, y, s, t):
    return _clock_face(x, y - 560 * s, 74 * s, t, speed=6.0)


def alarm_clock(x, y, s, t):
    stand_top = y - 105 * s
    out = rect(x - 85 * s, stand_top, 170 * s, 14 * s, WOOD, rx=4 * s) + rect(x - 75 * s, stand_top + 14 * s, 150 * s, 91 * s, WOOD_D, rx=4 * s)
    cx, cy, r = x, stand_top - 58 * s, 56 * s
    ringing = (t % 3.0) < 1.8
    angle = 5.0 * math.sin(t * 46) if ringing else 0.0
    body = (line(cx - 38 * s, cy + r - 4 * s, cx - 52 * s, cy + r + 18 * s, "#2b2f36", 7 * s) + line(cx + 38 * s, cy + r - 4 * s, cx + 52 * s, cy + r + 18 * s, "#2b2f36", 7 * s)
            + circle(cx - 36 * s, cy - r + 6 * s, 20 * s, "#d9b44a") + circle(cx + 36 * s, cy - r + 6 * s, 20 * s, "#d9b44a")
            + line(cx, cy - r - 4 * s, cx, cy - r - 24 * s, "#2b2f36", 6 * s)
            + circle(cx, cy, r, "#d64545", stroke="#8f2a2a", stroke_width=5 * s) + _clock_face(cx, cy, r * 0.78, t, 3.0))
    out += group(body, transform=f"rotate({angle:.2f} {cx:.1f} {cy:.1f})")
    if ringing:  # sound waves
        for i, side in enumerate((-1, 1)):
            for k in range(2):
                grow = (t * 2.6 + k * 0.5) % 1.0
                out += path(f"M{cx + side * (r + 24 * s + grow * 30 * s):.1f},{cy - 30 * s:.1f} Q{cx + side * (r + 44 * s + grow * 34 * s):.1f},{cy:.1f} "
                            f"{cx + side * (r + 24 * s + grow * 30 * s):.1f},{cy + 30 * s:.1f}", "none", stroke="#f2c14e",
                            stroke_width=5 * s, stroke_linecap="round", opacity=0.9 * (1 - grow))
    return out


def coffee(x, y, s, t):
    top = y - 130 * s
    out = table(x, y, s, t)
    mx = x
    out += rect(mx - 38 * s, top - 74 * s, 76 * s, 74 * s, "#f4efe6", rx=10 * s, stroke="#bdb5a6", stroke_width=3 * s)
    out += path(f"M{mx + 38 * s:.1f},{top - 56 * s:.1f} q{34 * s:.1f},{4 * s:.1f} 0,{34 * s:.1f}", "none", stroke="#f4efe6", stroke_width=9 * s, stroke_linecap="round")
    out += ellipse(mx, top - 70 * s, 32 * s, 7 * s, "#5a3a22")
    for i in range(3):  # steam curls rising and fading
        k = (t * 0.7 + i / 3) % 1.0
        sx = mx + (i - 1) * 20 * s + math.sin(t * 3 + i) * 6 * s
        out += path(f"M{sx:.1f},{top - 84 * s - k * 90 * s:.1f} q{10 * s:.1f},{-14 * s:.1f} 0,{-28 * s:.1f}", "none",
                    stroke="#ffffff", stroke_width=5 * s, stroke_linecap="round", opacity=0.6 * (1 - k))
    return out


def hourglass(x, y, s, t):
    top, bottom = y - 250 * s, y - 20 * s
    level = (t % 8.0) / 8.0  # sand drains over 8 seconds, then flips
    glass = _poly([(x - 55 * s, top), (x + 55 * s, top), (x + 6 * s, (top + bottom) / 2), (x + 55 * s, bottom), (x - 55 * s, bottom), (x - 6 * s, (top + bottom) / 2)],
                  "#cfe6ee", opacity=0.35, stroke="#8aa7b0", stroke_width=4 * s)
    upper_h = 100 * (1 - level) * s
    sand = _poly([(x - 50 * s + 50 * s * level * 0.6, top + 100 * s - upper_h + 8 * s), (x + 50 * s - 50 * s * level * 0.6, top + 100 * s - upper_h + 8 * s),
                  (x + 5 * s, top + 108 * s), (x - 5 * s, top + 108 * s)], "#e0b64c") if level < 0.95 else ""
    pile = _poly([(x - 48 * s, bottom - 2 * s), (x + 48 * s, bottom - 2 * s), (x + 4 * s, bottom - 30 * s - 70 * s * level), (x - 4 * s, bottom - 30 * s - 70 * s * level)], "#e0b64c")
    stream = line(x, (top + bottom) / 2 - 8 * s, x, bottom - 30 * s - 70 * s * level, "#e0b64c", 3 * s) if level < 0.97 else ""
    cap = rect(x - 64 * s, top - 12 * s, 128 * s, 12 * s, WOOD_D, rx=3 * s) + rect(x - 64 * s, bottom, 128 * s, 12 * s, WOOD_D, rx=3 * s)
    return sand + pile + stream + glass + cap


def calendar(x, y, s, t):
    left, top, w, h = x - 80 * s, y - 540 * s, 160 * s, 180 * s
    out = rect(left, top, w, h, "#fbfaf4", rx=8 * s, stroke="#bdb5a6", stroke_width=3 * s) + rect(left, top, w, 42 * s, "#d64545", rx=8 * s)
    out += circle(left + 34 * s, top, 7 * s, "#2b2f36") + circle(left + w - 34 * s, top, 7 * s, "#2b2f36")
    today = int(t // 2.0) % 20  # a day is ticked off every two seconds
    for i in range(20):
        cx, cy = left + (22 + (i % 5) * 29) * s, top + (64 + (i // 5) * 30) * s
        out += circle(cx, cy, 8 * s, "#d64545" if i <= today else "#d8d4c8", opacity=1 if i <= today else 0.9)
    return out


def lightbulb(x, y, s, t):
    glow = 0.5 + 0.5 * math.sin(t * 3.0)
    cy = y - 480 * s
    return (line(x, y - 800 * s, x, cy - 40 * s, "#2b2f36", 4 * s) + circle(x, cy, (110 + 30 * glow) * s, "#ffe27a", opacity=0.06 + 0.2 * glow)
            + circle(x, cy, 46 * s, "#ffe27a", stroke="#d9b44a", stroke_width=4 * s) + rect(x - 18 * s, cy + 40 * s, 36 * s, 24 * s, "#8a8f98", rx=4 * s)
            + path(f"M{x - 12 * s:.1f},{cy + 28 * s:.1f} q{12 * s:.1f},{-28 * s:.1f} {24 * s:.1f},0", "none", stroke="#d9a000", stroke_width=3 * s))


# ---- things that can appear anywhere a story names them -------------------------------------------------

def money(x, y, s, t):
    """A stack of cash with a few bills fluttering up from it."""
    out = ellipse(x, y, 90 * s, 12 * s, "#000", opacity=0.22)
    for i in range(5):
        out += rect(x - 70 * s, y - (18 + i * 17) * s, 140 * s, 18 * s, "#5fae6b" if i % 2 else "#4a9a5a", rx=4 * s, stroke="#2f6b3c", stroke_width=2 * s)
        out += rect(x - 14 * s, y - (15 + i * 17) * s, 28 * s, 12 * s, "#2f6b3c", rx=3 * s)
    for i in range(4):
        k = (t * 0.35 + i / 4) % 1.0
        bx, by = x + math.sin(k * 6 + i * 2) * 60 * s, y - (110 + k * 190) * s
        out += group(rect(-26 * s, -13 * s, 52 * s, 26 * s, "#7ccb86", rx=3 * s, stroke="#2f6b3c", stroke_width=2 * s)
                     + circle(0, 0, 7 * s, "#2f6b3c"), transform=f"translate({bx:.1f} {by:.1f}) rotate({math.sin(t * 2 + i) * 25:.1f})",
                     opacity=min(1.0, (1 - k) * 2.5))
    return out


def coins(x, y, s, t):
    out = ellipse(x, y, 80 * s, 11 * s, "#000", opacity=0.22)
    for i, (dx, dy) in enumerate([(-40, 0), (0, 0), (40, 0), (-20, -16), (20, -16), (0, -32)]):
        out += ellipse(x + dx * s, y - 10 * s + dy * s, 26 * s, 10 * s, "#e6b422", stroke="#a67c00", stroke_width=2 * s)
    glint = 0.5 + 0.5 * math.sin(t * 4)
    return out + circle(x + 8 * s, y - 52 * s, 5 * s, "#fff", opacity=glint)


def duck(x, y, s, t):
    """A yellow duck that waddles side to side."""
    wob = math.sin(t * 5)
    ox = math.sin(t * 1.4) * 40 * s
    cx = x + ox
    out = ellipse(cx, y, 70 * s, 10 * s, "#000", opacity=0.22)
    body = (ellipse(0, -52 * s, 62 * s, 42 * s, "#f6d233") + path(f"M{40 * s:.1f},{-60 * s:.1f} q{30 * s:.1f},{-6 * s:.1f} {50 * s:.1f},{-40 * s:.1f} q{-30 * s:.1f},{14 * s:.1f} {-50 * s:.1f},{14 * s:.1f}", "#f6d233")
            + circle(52 * s, -96 * s, 30 * s, "#f6d233") + ellipse(78 * s, -88 * s, 22 * s, 9 * s, "#f08a24")
            + circle(58 * s, -104 * s, 4.5 * s, "#1b1f24") + ellipse(-10 * s, -54 * s, 30 * s, 17 * s, "#e8bd1c")
            + path(f"M{-60 * s:.1f},{-60 * s:.1f} l{-22 * s:.1f},{-14 * s:.1f} l{8 * s:.1f},{22 * s:.1f}", "#f6d233"))
    feet = rect(-20 * s, -8 * s, 26 * s, 8 * s, "#f08a24", rx=3 * s) + rect(14 * s, -8 * s, 26 * s, 8 * s, "#f08a24", rx=3 * s)
    return out + group(feet + body, transform=f"translate({cx:.1f} {y:.1f}) rotate({wob * 4:.1f})")


def clown(x, y, s, t):
    """A small clown: rainbow wig, red nose, baggy suit, waving arm."""
    sway = math.sin(t * 3) * 3
    out = ellipse(x, y, 70 * s, 11 * s, "#000", opacity=0.22)
    out += rect(x - 38 * s, y - 14 * s, 34 * s, 14 * s, "#e8483c", rx=7 * s) + rect(x + 4 * s, y - 14 * s, 34 * s, 14 * s, "#e8483c", rx=7 * s)
    out += rect(x - 30 * s, y - 110 * s, 22 * s, 100 * s, "#f3c11e") + rect(x + 8 * s, y - 110 * s, 22 * s, 100 * s, "#3b8be0")
    out += ellipse(x, y - 160 * s, 62 * s, 70 * s, "#7a4ec9") + ellipse(x, y - 160 * s, 62 * s, 70 * s, "#e8483c", opacity=0.0)
    wave = math.sin(t * 6) * 20
    out += line(x + 54 * s, y - 190 * s, x + 90 * s, y - 250 * s + wave * s, "#3b8be0", 16 * s)
    out += circle(x + 92 * s, y - 254 * s + wave * s, 11 * s, "#fff")
    out += line(x - 54 * s, y - 190 * s, x - 86 * s, y - 130 * s, "#3b8be0", 16 * s) + circle(x - 88 * s, y - 126 * s, 11 * s, "#fff")
    for i, c in enumerate(["#e8483c", "#f3c11e", "#4fb06d", "#3b8be0"]):  # wig tufts
        out += circle(x - 66 * s + i * 8 * s, y - 262 * s + abs(i - 1.5) * 8 * s, 24 * s, c)
        out += circle(x + 66 * s - i * 8 * s, y - 262 * s + abs(i - 1.5) * 8 * s, 24 * s, c) if i < 2 else ""
    out += circle(x + sway * 0.2, y - 262 * s, 30 * s, "#e8483c", opacity=0.0)
    out += circle(x, y - 270 * s, 50 * s, "#f6e3d0", stroke="#c9a98c", stroke_width=2 * s)
    out += circle(x - 18 * s, y - 280 * s, 6 * s, "#1b1f24") + circle(x + 18 * s, y - 280 * s, 6 * s, "#1b1f24")
    out += circle(x, y - 262 * s, 12 * s, "#e8231e") + path(f"M{x - 20 * s:.1f},{y - 244 * s:.1f} q{20 * s:.1f},{18 * s:.1f} {40 * s:.1f},0", "none", stroke="#e8231e", stroke_width=5 * s)
    return group(out, transform=f"rotate({sway * 0.3:.2f} {x:.1f} {y:.1f})")


def dog(x, y, s, t):
    wag = math.sin(t * 12) * 18
    out = ellipse(x, y, 80 * s, 10 * s, "#000", opacity=0.22)
    out += rect(x - 56 * s, y - 40 * s, 14 * s, 40 * s, "#a8794a") + rect(x - 22 * s, y - 40 * s, 14 * s, 40 * s, "#a8794a")
    out += rect(x + 12 * s, y - 40 * s, 14 * s, 40 * s, "#a8794a") + rect(x + 44 * s, y - 40 * s, 14 * s, 40 * s, "#a8794a")
    out += ellipse(x, y - 62 * s, 74 * s, 34 * s, "#c08a56")
    out += line(x - 68 * s, y - 70 * s, x - 96 * s, y - 100 * s + wag * s, "#c08a56", 11 * s)
    out += circle(x + 70 * s, y - 96 * s, 30 * s, "#c08a56") + ellipse(x + 98 * s, y - 88 * s, 18 * s, 13 * s, "#e1b78a")
    out += ellipse(x + 56 * s, y - 118 * s, 11 * s, 22 * s, "#8a5c33") + circle(x + 98 * s, y - 94 * s, 5 * s, "#1b1f24")
    return out + circle(x + 78 * s, y - 104 * s, 4.5 * s, "#1b1f24")


def cat(x, y, s, t):
    sway = math.sin(t * 2.5) * 16
    out = ellipse(x, y, 60 * s, 9 * s, "#000", opacity=0.22)
    out += path(f"M{x - 40 * s:.1f},{y - 20 * s:.1f} q{-50 * s:.1f},{-30 * s:.1f} {-20 * s + sway * s:.1f},{-90 * s:.1f}", "none", stroke="#6b6f78", stroke_width=12 * s, stroke_linecap="round")
    out += ellipse(x, y - 44 * s, 46 * s, 40 * s, "#7f838c") + circle(x + 24 * s, y - 96 * s, 30 * s, "#7f838c")
    out += _poly([(x + 2 * s, y - 112 * s), (x + 6 * s, y - 148 * s), (x + 26 * s, y - 120 * s)], "#7f838c")
    out += _poly([(x + 28 * s, y - 120 * s), (x + 48 * s, y - 148 * s), (x + 50 * s, y - 108 * s)], "#7f838c")
    out += circle(x + 16 * s, y - 100 * s, 4 * s, "#1b1f24") + circle(x + 36 * s, y - 100 * s, 4 * s, "#1b1f24") + circle(x + 26 * s, y - 90 * s, 3 * s, "#e58aa0")
    return out


def pizza(x, y, s, t):
    top = y - 130 * s
    out = table(x, y, s, t)
    out += ellipse(x, top - 8 * s, 90 * s, 14 * s, "#d9a35b") + ellipse(x, top - 12 * s, 80 * s, 11 * s, "#f0c24a")
    for dx, dy in [(-40, 0), (-8, 3), (30, -1), (52, 3), (-62, 4), (12, -3)]:
        out += ellipse(x + dx * s, top - 12 * s + dy * s, 9 * s, 3.5 * s, "#c8442f")
    return out


def burger(x, y, s, t):
    top = y - 130 * s
    out = table(x, y, s, t)
    out += ellipse(x, top - 6 * s, 56 * s, 10 * s, "#d98f3d") + rect(x - 52 * s, top - 22 * s, 104 * s, 14 * s, "#6b3d22", rx=7 * s)
    out += rect(x - 56 * s, top - 30 * s, 112 * s, 8 * s, "#5fae3b", rx=4 * s) + rect(x - 50 * s, top - 36 * s, 100 * s, 7 * s, "#f3c11e")
    return out + path(f"M{x - 54 * s:.1f},{top - 36 * s:.1f} a{54 * s:.1f},{40 * s:.1f} 0 0 1 {108 * s:.1f},0 z", "#e0a04c")


def rocket(x, y, s, t):
    bob = math.sin(t * 2) * 6 * s
    flame = 30 + 14 * math.sin(t * 18)
    by = y + bob
    out = ellipse(x, y, 60 * s, 9 * s, "#000", opacity=0.22)
    out += _poly([(x - 20 * s, by - 20 * s), (x + 20 * s, by - 20 * s), (x, by - 20 * s + flame * s)], "#ff9a2e")
    out += _poly([(x - 36 * s, by - 90 * s), (x - 70 * s, by - 30 * s), (x - 36 * s, by - 40 * s)], "#d64545") + _poly([(x + 36 * s, by - 90 * s), (x + 70 * s, by - 30 * s), (x + 36 * s, by - 40 * s)], "#d64545")
    out += path(f"M{x - 36 * s:.1f},{by - 20 * s:.1f} L{x - 36 * s:.1f},{by - 170 * s:.1f} Q{x:.1f},{by - 270 * s:.1f} {x + 36 * s:.1f},{by - 170 * s:.1f} L{x + 36 * s:.1f},{by - 20 * s:.1f} Z", "#eceff4", stroke="#9aa3b2", stroke_width=3 * s)
    return out + circle(x, by - 150 * s, 17 * s, "#6cb8ee", stroke="#3b6e99", stroke_width=4 * s) + rect(x - 36 * s, by - 80 * s, 72 * s, 10 * s, "#d64545")


def robot(x, y, s, t):
    blink = 1.0 if (t % 3.0) > 0.15 else 0.1
    out = ellipse(x, y, 70 * s, 10 * s, "#000", opacity=0.22)
    out += rect(x - 40 * s, y - 40 * s, 24 * s, 40 * s, "#7c8794") + rect(x + 16 * s, y - 40 * s, 24 * s, 40 * s, "#7c8794")
    out += rect(x - 56 * s, y - 170 * s, 112 * s, 134 * s, "#a9b4c2", rx=12 * s, stroke="#6a7584", stroke_width=3 * s)
    out += rect(x - 76 * s, y - 160 * s, 18 * s, 80 * s, "#7c8794", rx=8 * s) + rect(x + 58 * s, y - 160 * s, 18 * s, 80 * s, "#7c8794", rx=8 * s)
    out += circle(x, y - 128 * s, 14 * s, "#4fd6c4", opacity=0.5 + 0.5 * math.sin(t * 3))
    out += rect(x - 46 * s, y - 270 * s, 92 * s, 80 * s, "#a9b4c2", rx=14 * s, stroke="#6a7584", stroke_width=3 * s)
    out += ellipse(x - 20 * s, y - 232 * s, 10 * s, 12 * s * blink, "#1b1f24") + ellipse(x + 20 * s, y - 232 * s, 10 * s, 12 * s * blink, "#1b1f24")
    return out + line(x, y - 270 * s, x, y - 300 * s, "#6a7584", 5 * s) + circle(x, y - 304 * s, 8 * s, "#d64545")


def heart(x, y, s, t):
    k = 1 + 0.12 * math.sin(t * 5) ** 2
    cy = y - 150 * s
    return group(path("M0,40 C-70,-10 -50,-70 0,-30 C50,-70 70,-10 0,40 Z", "#e8483c", stroke="#a82820", stroke_width=4),
                 transform=f"translate({x:.1f} {cy:.1f}) scale({s * 1.5 * k:.3f})")


def bicycle(x, y, s, t):
    out = ellipse(x, y, 100 * s, 9 * s, "#000", opacity=0.2)
    for cx in (x - 62 * s, x + 62 * s):
        out += circle(cx, y - 40 * s, 40 * s, "none", stroke="#2b2f36", stroke_width=6 * s)
        for i in range(6):
            a = t * 4 + i * math.pi / 3
            out += line(cx, y - 40 * s, cx + math.cos(a) * 38 * s, y - 40 * s + math.sin(a) * 38 * s, "#8a8f98", 1.5 * s)
    out += _poly([(x - 62 * s, y - 40 * s), (x - 6 * s, y - 40 * s), (x + 20 * s, y - 100 * s), (x - 40 * s, y - 100 * s)], "none", stroke="#d64545", stroke_width=6 * s)
    out += line(x + 20 * s, y - 100 * s, x + 62 * s, y - 40 * s, "#d64545", 6 * s) + line(x + 20 * s, y - 100 * s, x + 28 * s, y - 118 * s, "#2b2f36", 6 * s)
    return out + rect(x - 54 * s, y - 112 * s, 30 * s, 9 * s, "#2b2f36", rx=4 * s)


def bus(x, y, s, t):
    out = ellipse(x, y, 150 * s, 12 * s, "#000", opacity=0.25)
    out += rect(x - 170 * s, y - 150 * s, 340 * s, 120 * s, "#f3b21b", rx=16 * s, stroke="#b27f0c", stroke_width=3 * s)
    for i in range(5):
        out += rect(x - 150 * s + i * 62 * s, y - 132 * s, 50 * s, 46 * s, "#bfe3f2", rx=6 * s)
    out += rect(x - 170 * s, y - 70 * s, 340 * s, 8 * s, "#2b2f36") + circle(x - 100 * s, y - 28 * s, 27 * s, "#2b2f36") + circle(x + 100 * s, y - 28 * s, 27 * s, "#2b2f36")
    return out + circle(x - 100 * s, y - 28 * s, 11 * s, "#8a8f98") + circle(x + 100 * s, y - 28 * s, 11 * s, "#8a8f98")


def key(x, y, s, t):
    glint = 0.5 + 0.5 * math.sin(t * 4)
    cy = y - 120 * s
    out = circle(x - 40 * s, cy, 34 * s, "none", stroke="#e6b422", stroke_width=14 * s) + line(x - 8 * s, cy, x + 90 * s, cy, "#e6b422", 14 * s)
    out += rect(x + 54 * s, cy, 12 * s, 30 * s, "#e6b422") + rect(x + 78 * s, cy, 12 * s, 22 * s, "#e6b422")
    return out + circle(x - 62 * s, cy - 24 * s, 5 * s, "#fff", opacity=glint)


# ---- slapstick and comedy props ---------------------------------------------------------------------------

def banana_peel(x, y, s, t):
    out = ellipse(x, y, 70 * s, 9 * s, "#000", opacity=0.2)
    for k, ang in enumerate((-55, 0, 55)):
        out += group(path(f"M0,0 q{22 * s:.1f},{-70 * s:.1f} {52 * s:.1f},{-36 * s:.1f} q{-8 * s:.1f},{26 * s:.1f} {-52 * s:.1f},{36 * s:.1f} Z", "#f3d23a", stroke="#b89a14", stroke_width=2 * s),
                     transform=f"translate({x:.1f} {y - 6 * s:.1f}) rotate({ang * 0.8:.1f})")
    return out + ellipse(x, y - 8 * s, 18 * s, 8 * s, "#f3d23a", stroke="#b89a14", stroke_width=2 * s)


def anvil(x, y, s, t):
    drop = 0.0
    out = ellipse(x, y, 80 * s, 10 * s, "#000", opacity=0.25)
    out += _poly([(x - 50 * s, y - 40 * s), (x + 50 * s, y - 40 * s), (x + 36 * s, y), (x - 36 * s, y)], "#4a4f57")
    out += _poly([(x - 90 * s, y - 80 * s), (x + 60 * s, y - 80 * s), (x + 60 * s, y - 40 * s), (x - 60 * s, y - 40 * s)], "#5d636c")
    out += _poly([(x - 90 * s, y - 80 * s), (x - 130 * s, y - 70 * s), (x - 90 * s, y - 60 * s)], "#5d636c")
    return out + rect(x - 88 * s, y - 84 * s, 146 * s, 8 * s, "#8a919c", rx=3 * s) + el("text", "1 TON", x=x - 30 * s, y=y - 14 * s, font_size=16 * s, font_family="sans-serif", font_weight="700", fill="#c9ced6")


def piano(x, y, s, t):
    out = ellipse(x, y, 130 * s, 10 * s, "#000", opacity=0.22)
    out += rect(x - 120 * s, y - 150 * s, 240 * s, 104 * s, "#1f2227", rx=8 * s)
    out += rect(x - 120 * s, y - 62 * s, 240 * s, 18 * s, "#f4f2ea", rx=3 * s)
    for i in range(13):
        out += rect(x - 120 * s + i * 18.4 * s, y - 62 * s, 1.5 * s, 18 * s, "#8a8f98")
        if i % 7 not in (2, 6):
            out += rect(x - 108 * s + i * 18.4 * s, y - 62 * s, 11 * s, 11 * s, "#1f2227")
    out += rect(x - 110 * s, y - 44 * s, 10 * s, 44 * s, "#262a30") + rect(x + 100 * s, y - 44 * s, 10 * s, 44 * s, "#262a30")
    return out + rect(x - 20 * s, y - 126 * s, 40 * s, 40 * s, "#2d3138", rx=4 * s)


def toilet(x, y, s, t):
    out = ellipse(x, y, 60 * s, 8 * s, "#000", opacity=0.2)
    out += rect(x - 36 * s, y - 130 * s, 40 * s, 80 * s, "#f2f5f7", rx=8 * s, stroke="#c4cdd3", stroke_width=2 * s)
    out += path(f"M{x - 20 * s:.1f},{y - 56 * s:.1f} h{90 * s:.1f} q0,{40 * s:.1f} {-50 * s:.1f},{40 * s:.1f} h{-20 * s:.1f} z", "#f2f5f7", stroke="#c4cdd3", stroke_width=2 * s)
    out += rect(x - 6 * s, y - 40 * s, 50 * s, 40 * s, "#e4e9ec") + ellipse(x + 20 * s, y - 56 * s, 40 * s, 8 * s, "#bfe3f2")
    return out + circle(x - 16 * s, y - 138 * s, 5 * s, "#9aa7ae")


def trampoline(x, y, s, t):
    out = ellipse(x, y, 130 * s, 9 * s, "#000", opacity=0.2)
    dip = math.sin(t * 6) * 6 * s
    out += path(f"M{x - 120 * s:.1f},{y - 70 * s:.1f} Q{x:.1f},{y - 70 * s + 24 * s + dip:.1f} {x + 120 * s:.1f},{y - 70 * s:.1f}", "none", stroke="#2b2f36", stroke_width=12 * s, stroke_linecap="round")
    for dx in (-110, -50, 50, 110):
        out += line(x + dx * s, y - 66 * s, x + dx * s * 1.05, y, "#8a8f98", 6 * s)
    return out + path(f"M{x - 120 * s:.1f},{y - 76 * s:.1f} L{x + 120 * s:.1f},{y - 76 * s:.1f}", "none", stroke="#3b8be0", stroke_width=8 * s)


def cannon(x, y, s, t):
    out = ellipse(x, y, 90 * s, 9 * s, "#000", opacity=0.22)
    out += group(rect(-40 * s, -26 * s, 150 * s, 52 * s, "#3a3f46", rx=24 * s) + rect(100 * s, -30 * s, 18 * s, 60 * s, "#2b2f36", rx=6 * s),
                 transform=f"translate({x:.1f} {y - 80 * s:.1f}) rotate({-18:.1f})")
    out += circle(x, y - 40 * s, 38 * s, "#5d4630", stroke="#2b2f36", stroke_width=5 * s) + circle(x, y - 40 * s, 10 * s, "#2b2f36")
    return out + circle(x - 56 * s, y - 112 * s, 6 * s, "#ff9a2e", opacity=0.5 + 0.5 * math.sin(t * 14))


def ufo(x, y, s, t):
    bob = math.sin(t * 2) * 10 * s
    cy = y - 250 * s + bob
    out = _poly([(x - 40 * s, cy + 20 * s), (x + 40 * s, cy + 20 * s), (x + 120 * s, y), (x - 120 * s, y)], "#cfeea8", opacity=0.22)
    out += ellipse(x, cy, 100 * s, 28 * s, "#9aa3b2", stroke="#6a7584", stroke_width=3 * s) + path(f"M{x - 46 * s:.1f},{cy - 12 * s:.1f} a{46 * s:.1f},{46 * s:.1f} 0 0 1 {92 * s:.1f},0 z", "#bfe8f2", opacity=0.9)
    for i in range(5):
        out += circle(x - 70 * s + i * 35 * s, cy + 8 * s, 6 * s, "#f6d233" if int(t * 4 + i) % 2 else "#e8483c")
    return out


def ghost(x, y, s, t):
    float_y = math.sin(t * 2.4) * 12 * s
    top = y - 230 * s + float_y
    out = path(f"M{x - 60 * s:.1f},{top + 160 * s:.1f} L{x - 60 * s:.1f},{top + 60 * s:.1f} a{60 * s:.1f},{60 * s:.1f} 0 0 1 {120 * s:.1f},0 L{x + 60 * s:.1f},{top + 160 * s:.1f} "
               f"l{-20 * s:.1f},{-18 * s:.1f} l{-20 * s:.1f},{18 * s:.1f} l{-20 * s:.1f},{-18 * s:.1f} l{-20 * s:.1f},{18 * s:.1f} l{-20 * s:.1f},{-18 * s:.1f} Z", "#f4f6fa", opacity=0.92, stroke="#cfd6de", stroke_width=3 * s)
    return out + ellipse(x - 20 * s, top + 70 * s, 8 * s, 12 * s, "#1b1f24") + ellipse(x + 20 * s, top + 70 * s, 8 * s, 12 * s, "#1b1f24") + ellipse(x, top + 100 * s, 10 * s, 14 * s, "#1b1f24")


def couch(x, y, s, t):
    out = ellipse(x, y, 140 * s, 10 * s, "#000", opacity=0.2)
    out += rect(x - 130 * s, y - 120 * s, 260 * s, 80 * s, "#a8574a", rx=18 * s) + rect(x - 150 * s, y - 80 * s, 50 * s, 60 * s, "#8f463b", rx=14 * s) + rect(x + 100 * s, y - 80 * s, 50 * s, 60 * s, "#8f463b", rx=14 * s)
    out += rect(x - 100 * s, y - 70 * s, 200 * s, 44 * s, "#bd6a5c", rx=10 * s) + rect(x - 130 * s, y - 24 * s, 12 * s, 24 * s, "#5d4630") + rect(x + 118 * s, y - 24 * s, 12 * s, 24 * s, "#5d4630")
    return out


def bomb(x, y, s, t):
    out = ellipse(x, y, 50 * s, 8 * s, "#000", opacity=0.22) + circle(x, y - 48 * s, 48 * s, "#2b2f36")
    out += circle(x - 16 * s, y - 64 * s, 10 * s, "#fff", opacity=0.25) + rect(x - 12 * s, y - 106 * s, 24 * s, 16 * s, "#4a4f57", rx=4 * s)
    out += path(f"M{x:.1f},{y - 106 * s:.1f} q{20 * s:.1f},{-26 * s:.1f} {34 * s:.1f},{-10 * s:.1f}", "none", stroke="#8a6a48", stroke_width=5 * s)
    spark = 0.6 + 0.4 * math.sin(t * 25)
    return out + circle(x + 36 * s, y - 118 * s, 9 * s * spark, "#ffb02e") + circle(x + 36 * s, y - 118 * s, 4 * s, "#fff")


def fire(x, y, s, t):
    out = ellipse(x, y, 70 * s, 8 * s, "#000", opacity=0.2)
    for i, (dx, hgt, col) in enumerate(((-40, 110, "#e8641f"), (0, 160, "#f08a24"), (40, 100, "#e8641f"), (0, 100, "#f6d233"))):
        flick = math.sin(t * 9 + i * 1.7) * 10 * s
        h = hgt * s + flick
        out += path(f"M{x + dx * s - 28 * s:.1f},{y:.1f} Q{x + dx * s - 30 * s:.1f},{y - h * 0.6:.1f} {x + dx * s + flick * 0.5:.1f},{y - h:.1f} Q{x + dx * s + 30 * s:.1f},{y - h * 0.6:.1f} {x + dx * s + 28 * s:.1f},{y:.1f} Z", col, opacity=0.95)
    return out


def piggybank(x, y, s, t):
    out = ellipse(x, y, 80 * s, 9 * s, "#000", opacity=0.22)
    out += ellipse(x, y - 64 * s, 76 * s, 54 * s, "#f0a3b5") + circle(x + 66 * s, y - 70 * s, 28 * s, "#f0a3b5") + ellipse(x + 90 * s, y - 66 * s, 14 * s, 11 * s, "#e58aa0")
    out += _poly([(x + 52 * s, y - 108 * s), (x + 64 * s, y - 134 * s), (x + 76 * s, y - 104 * s)], "#e58aa0")
    out += rect(x - 36 * s, y - 118 * s, 44 * s, 6 * s, "#c9647f", rx=3 * s) + circle(x + 70 * s, y - 80 * s, 4 * s, "#1b1f24")
    return out + rect(x - 44 * s, y - 16 * s, 16 * s, 16 * s, "#e58aa0") + rect(x + 28 * s, y - 16 * s, 16 * s, 16 * s, "#e58aa0")


def ice_cream(x, y, s, t):
    drip = (t * 0.3) % 1.0
    out = _poly([(x - 36 * s, y - 130 * s), (x + 36 * s, y - 130 * s), (x, y - 20 * s)], "#d9a35b", stroke="#a67c3d", stroke_width=2 * s)
    out += circle(x, y - 150 * s, 44 * s, "#f0a3b5") + circle(x - 22 * s, y - 128 * s, 28 * s, "#f6e3b0") + circle(x + 24 * s, y - 130 * s, 26 * s, "#8a5a3a")
    out += circle(x, y - 196 * s, 10 * s, "#d64545")
    return out + ellipse(x + 30 * s, y - 118 * s + drip * 40 * s, 5 * s, 9 * s, "#8a5a3a", opacity=1 - drip)


def megaphone(x, y, s, t):
    pulse = 1 + 0.06 * math.sin(t * 9)
    out = path(f"M{x - 40 * s:.1f},{y - 110 * s:.1f} L{x + 50 * s:.1f},{y - 150 * s:.1f} L{x + 50 * s:.1f},{y - 70 * s:.1f} L{x - 40 * s:.1f},{y - 90 * s:.1f} Z", "#e8483c")
    out += rect(x - 70 * s, y - 112 * s, 32 * s, 24 * s, "#2b2f36", rx=6 * s) + rect(x - 60 * s, y - 88 * s, 12 * s, 32 * s, "#2b2f36")
    for i in range(3):
        out += path(f"M{x + (68 + i * 22) * s:.1f},{y - 130 * s - i * 6 * s:.1f} q{14 * s * pulse:.1f},{20 * s:.1f} 0,{40 * s + i * 12 * s:.1f}", "none", stroke="#2b2f36", stroke_width=4 * s, stroke_linecap="round", opacity=1 - i * 0.25)
    return out


def treasure_chest(x, y, s, t):
    out = ellipse(x, y, 90 * s, 9 * s, "#000", opacity=0.22)
    out += rect(x - 80 * s, y - 70 * s, 160 * s, 70 * s, "#8a5a33", rx=6 * s) + path(f"M{x - 80 * s:.1f},{y - 70 * s:.1f} a{80 * s:.1f},{50 * s:.1f} 0 0 1 {160 * s:.1f},0 Z", "#a06b3c")
    out += rect(x - 80 * s, y - 52 * s, 160 * s, 10 * s, "#e6b422") + rect(x - 10 * s, y - 64 * s, 20 * s, 26 * s, "#e6b422", rx=4 * s) + circle(x, y - 52 * s, 4 * s, "#5d4630")
    glint = 0.5 + 0.5 * math.sin(t * 4)
    return out + circle(x + 50 * s, y - 112 * s, 6 * s, "#fff", opacity=glint)


def guitar(x, y, s, t):
    out = ellipse(x - 40 * s, y - 20 * s, 60 * s, 12 * s, "#000", opacity=0.18)
    body = ellipse(0, 0, 50 * s, 60 * s, "#c9843c", stroke="#8a5a2a", stroke_width=3 * s) + ellipse(0, -44 * s, 36 * s, 40 * s, "#c9843c") + circle(0, -6 * s, 16 * s, "#2b2f36")
    body += rect(-6 * s, -240 * s, 12 * s, 190 * s, "#5d3a1f") + rect(-12 * s, -262 * s, 24 * s, 30 * s, "#3a2412", rx=4 * s)
    return out + group(body, transform=f"translate({x:.1f} {y - 66 * s:.1f}) rotate({12 + math.sin(t * 3) * 1.5:.1f})")


PROPS: dict[str, Prop] = {
    "table": table, "cake": cake, "chair": chair, "desk": desk, "bed": bed, "crib": crib, "highchair": highchair,
    "tv": tv, "bookshelf": bookshelf, "fridge": fridge, "stove": stove, "door": door, "tree": tree, "bush": bush,
    "bench": bench, "swing": swing, "slide": slide, "ball": ball, "balloons": balloons, "gift": gift,
    "campfire": campfire, "tent": tent, "car": car, "house": house, "fence": fence, "traffic_light": traffic_light,
    "computer": computer, "lockers": lockers, "flag": flag, "plant": plant, "lamp": lamp, "blocks": blocks,
    "trophy": trophy, "podium": podium, "umbrella": umbrella,
    "alarm_clock": alarm_clock, "wall_clock": wall_clock, "coffee": coffee, "hourglass": hourglass, "calendar": calendar,
    "lightbulb": lightbulb,
    "money": money, "coins": coins, "duck": duck, "clown": clown, "dog": dog, "cat": cat, "pizza": pizza,
    "banana_peel": banana_peel, "anvil": anvil, "piano": piano, "toilet": toilet, "trampoline": trampoline, "cannon": cannon,
    "ufo": ufo, "ghost": ghost, "couch": couch, "bomb": bomb, "fire": fire, "piggybank": piggybank, "ice_cream": ice_cream,
    "megaphone": megaphone, "treasure_chest": treasure_chest, "guitar": guitar,
    "burger": burger, "rocket": rocket, "robot": robot, "heart": heart, "bicycle": bicycle, "bus": bus, "key": key,
}


def draw_prop(name: str, x: float, y: float, scale: float, t: float) -> str:
    return group(PROPS[name](x, y, scale, t))
