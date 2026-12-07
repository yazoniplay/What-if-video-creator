"""Round-headed stick-figure characters, drawn from a spec.

All proportions are fractions of the character's height H. The local origin
(0, 0) is the point on the ground under the character; y grows downward, so
the body is drawn at negative y.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from whatif.render.svg import (
    BLACK, Canvas, circle, darken, el, ellipse, group, lighten, line, path, rect,
)

if TYPE_CHECKING:
    from whatif.render.spec import CharacterSpec

CHARACTER_HEIGHT = 0.44  # fraction of canvas height at scale 1

# Arm poses: (elbow_x, elbow_y, hand_x, hand_y) in units of H, relative to the
# shoulder joint. The left arm is the mirror of the right unless listed.
_STAND_R = (0.06, 0.15, 0.055, 0.30)
_ARM_POSES: dict[str, tuple[tuple, tuple]] = {
    "stand": (_STAND_R, (-0.06, 0.15, -0.055, 0.30)),
    "wave": ((0.13, 0.02, 0.16, -0.12), (-0.06, 0.15, -0.055, 0.30)),
    "hands_on_head": ((0.17, 0.0, 0.105, -0.14), (-0.17, 0.0, -0.105, -0.14)),
    "arms_out": ((0.15, 0.08, 0.25, 0.02), (-0.15, 0.08, -0.25, 0.02)),
    "hold": ((0.13, 0.13, 0.05, 0.10), (-0.13, 0.13, -0.05, 0.10)),
    "point": ((0.14, 0.05, 0.27, 0.02), (-0.06, 0.15, -0.055, 0.30)),
    # Base poses for animated actions; anim.py adds the motion on top.
    "clap": ((0.10, 0.13, 0.03, 0.09), (-0.10, 0.13, -0.03, 0.09)),
    "jump": ((0.14, 0.02, 0.20, -0.08), (-0.14, 0.02, -0.20, -0.08)),
    "cheer": ((0.12, -0.02, 0.15, -0.20), (-0.12, -0.02, -0.15, -0.20)),
    "dance": ((0.15, 0.06, 0.24, 0.0), (-0.15, 0.06, -0.24, 0.0)),
    "shrug": ((0.12, 0.08, 0.17, 0.0), (-0.12, 0.08, -0.17, 0.0)),
    "think": ((0.10, 0.07, 0.03, -0.05), (-0.06, 0.15, -0.02, 0.12)),
    "raise_hand": ((0.07, -0.05, 0.08, -0.24), (-0.06, 0.15, -0.055, 0.30)),
    "laugh": ((0.13, 0.13, 0.05, 0.10), (-0.13, 0.13, -0.05, 0.10)),
    "cry": ((0.09, 0.0, 0.035, -0.14), (-0.09, 0.0, -0.035, -0.14)),
    "write": ((0.12, 0.0, 0.22, -0.06), (-0.06, 0.15, -0.055, 0.30)),
}
SEATED_REST: tuple[tuple, tuple] = ((0.10, 0.14, 0.16, 0.19), (-0.10, 0.14, -0.16, 0.19))  # hands forward, on a desk


Joints = tuple[float, float, float, float]  # elbow x/y, hand x/y in units of H


@dataclass(frozen=True)
class CharAnim:
    """Everything that changes frame to frame for one character."""

    dx: float = 0.0           # horizontal offset in px (entrance walk)
    bob: float = 0.0          # vertical offset in px
    lean: float = 0.0         # body rotation in degrees
    arm_r: Joints | None = None
    arm_l: Joints | None = None
    walk: float | None = None  # leg stride phase in cycles; None = standing
    stride: float = 1.0       # 0..1 stride amplitude while walking
    mouth: float = 0.0        # 0 closed .. 1 wide open
    blink: bool = False
    head_tilt: float = 0.0    # degrees
    seated: bool = False      # sitting: hips lowered, thighs forward
    expression: str | None = None  # overrides the spec's expression (laughing, crying)


@dataclass(frozen=True)
class Drawn:
    body: str
    head_x: float  # canvas coordinates of the head centre, for the label
    head_y: float
    head_r: float
    top_y: float


def _hair(cv: Canvas, kind: str, color: str, hr: float, cy: float) -> tuple[str, str]:
    """Return (behind_head, on_head) SVG for a hairstyle."""
    if kind == "none":
        return "", ""
    fringe = path(
        f"M{-hr:.1f},{cy:.1f} A{hr:.1f},{hr:.1f} 0 0 1 {hr:.1f},{cy:.1f} "
        f"Q{0.5 * hr:.1f},{cy - 0.45 * hr:.1f} {-0.15 * hr:.1f},{cy - 0.42 * hr:.1f} "
        f"Q{-0.7 * hr:.1f},{cy - 0.35 * hr:.1f} {-hr:.1f},{cy:.1f} Z",
        color,
    )
    if kind == "short":
        return "", fringe
    if kind == "bun":
        bun = circle(0, cy - hr - 0.06 * hr, 0.34 * hr, color)
        return bun, fringe
    if kind == "long":
        side = lambda sign: rect(  # noqa: E731
            sign * hr * 0.98 - 0.26 * hr, cy - 0.1 * hr, 0.52 * hr, 2.1 * hr, color, rx=0.26 * hr
        )
        return side(-1) + side(1), fringe
    if kind == "curly":
        puffs = "".join(circle(math.cos(a) * hr * 0.85, cy - hr * 0.1 + math.sin(a) * hr * 0.85, hr * 0.38, color)
                        for a in [math.pi + i * math.pi / 6 for i in range(7)])
        return puffs, ""
    if kind == "spiky":
        spikes = "".join(path(f"M{-hr * 0.9 + i * hr * 0.45:.1f},{cy - hr * 0.55:.1f} L{-hr * 0.7 + i * hr * 0.45:.1f},{cy - hr * 1.45:.1f} "
                              f"L{-hr * 0.45 + i * hr * 0.45:.1f},{cy - hr * 0.55:.1f} Z", color) for i in range(5))
        return "", spikes + fringe
    if kind == "pigtails":
        tails = "".join(circle(sign * hr * 1.12, cy + hr * 0.2, hr * 0.3, color) + rect(sign * hr * 1.12 - hr * 0.1, cy + hr * 0.25, hr * 0.2, hr * 0.8, color, rx=hr * 0.1)
                        for sign in (-1, 1))
        return tails, fringe
    if kind == "ponytail":
        tail = path(f"M{-hr * 0.8:.1f},{cy - hr * 0.5:.1f} q{-hr * 0.9:.1f},{hr * 0.1:.1f} {-hr * 0.7:.1f},{hr * 1.5:.1f} "
                    f"q{hr * 0.3:.1f},{-hr * 0.5:.1f} {hr * 0.6:.1f},{-hr * 1.1:.1f} Z", color)
        return tail, fringe
    if kind == "bob":
        side = lambda sign: rect(sign * hr * 0.98 - 0.3 * hr, cy - 0.1 * hr, 0.6 * hr, 1.15 * hr, color, rx=0.3 * hr)  # noqa: E731
        return side(-1) + side(1), fringe
    if kind == "mohawk":
        return "", "".join(path(f"M{-hr * 0.3 + i * hr * 0.2:.1f},{cy - hr * 0.9:.1f} L{-hr * 0.2 + i * hr * 0.2:.1f},{cy - hr * 1.55:.1f} "
                               f"L{i * hr * 0.2 + hr * 0.0:.1f},{cy - hr * 0.9:.1f} Z", color) for i in range(4))
    if kind == "balding":
        return "".join(circle(sign * hr * 0.92, cy + hr * 0.02, hr * 0.26, color) for sign in (-1, 1)), ""
    if kind == "cap":
        r = hr * 1.05
        base = cy - 0.3 * hr
        cap = path(
            f"M{-r:.1f},{base:.1f} A{r:.1f},{r:.1f} 0 0 1 {r:.1f},{base:.1f} Z",
            color,
        )
        band = rect(-r, base - 0.1 * hr, 2 * r, 0.16 * hr, darken(color, 0.16), rx=0.05 * hr)
        return "", cap + band
    return "", ""


def _face(hr: float, cy: float, skin: str, expression: str, glasses: bool,
          mouth: float = 0.0, blink: bool = False) -> str:
    # The face is black with a thin skin-coloured crescent on one side.
    parts = [circle(0, cy, hr, skin)]
    parts.append(
        el("g", circle(-0.17 * hr, cy, hr, BLACK), clip_path="url(#CLIP)")
    )
    x1, x2 = -0.40 * hr, 0.18 * hr
    ey = cy - 0.05 * hr
    white, soft = "#f4f4f2", "#e4e4e1"
    mouth_x = (x1 + x2) / 2
    my = cy + 0.5 * hr

    def eye(x: float, r: float, pupil: float) -> str:
        if blink:
            return line(x - 0.17 * hr, ey + 0.03 * hr, x + 0.17 * hr, ey + 0.03 * hr, white, 0.07 * hr)
        return circle(x, ey, r, white) + circle(x + 0.03 * hr, ey + 0.02 * hr, pupil, BLACK)

    def curve(depth: float, half: float = 0.17) -> str:
        return path(
            f"M{mouth_x - half * hr:.1f},{my + (0.06 if depth < 0 else -0.04) * hr:.1f} "
            f"Q{mouth_x:.1f},{my + depth * hr:.1f} {mouth_x + half * hr:.1f},"
            f"{my + (0.06 if depth < 0 else -0.04) * hr:.1f}",
            "none", stroke=soft, stroke_width=0.07 * hr, stroke_linecap="round")

    if expression == "happy":
        arc = lambda x: path(  # noqa: E731
            f"M{x - 0.17 * hr:.1f},{ey + 0.06 * hr:.1f} "
            f"Q{x:.1f},{ey - 0.2 * hr:.1f} {x + 0.17 * hr:.1f},{ey + 0.06 * hr:.1f}",
            "none", stroke=white, stroke_width=0.075 * hr, stroke_linecap="round",
        )
        parts += [arc(x1), arc(x2)]
        resting = curve(0.2, 0.2)
    elif expression == "surprised":
        parts += [eye(x1, 0.25 * hr, 0.07 * hr), eye(x2, 0.25 * hr, 0.07 * hr)]
        resting = ellipse(mouth_x, my + 0.05 * hr, 0.09 * hr, 0.12 * hr, soft)
    elif expression == "worried":
        parts += [eye(x1, 0.2 * hr, 0.1 * hr), eye(x2, 0.2 * hr, 0.1 * hr)]
        brow = lambda xa, ya, xb, yb: line(xa, ya, xb, yb, white, 0.06 * hr)  # noqa: E731
        parts.append(brow(x1 - 0.2 * hr, ey - 0.2 * hr, x1 + 0.2 * hr, ey - 0.34 * hr))
        parts.append(brow(x2 - 0.2 * hr, ey - 0.34 * hr, x2 + 0.2 * hr, ey - 0.2 * hr))
        resting = curve(-0.1)
    elif expression == "tired":
        parts += [eye(x1, 0.2 * hr, 0.1 * hr), eye(x2, 0.2 * hr, 0.1 * hr)]
        if not blink:
            for x in (x1, x2):  # heavy upper lids cover the top of each eye, with bags beneath
                parts.append(path(f"M{x - 0.24 * hr:.1f},{ey - 0.26 * hr:.1f} L{x + 0.24 * hr:.1f},{ey - 0.26 * hr:.1f} "
                                  f"L{x + 0.24 * hr:.1f},{ey + 0.0 * hr:.1f} L{x - 0.24 * hr:.1f},{ey + 0.0 * hr:.1f} Z", BLACK))
                parts.append(line(x - 0.22 * hr, ey, x + 0.22 * hr, ey, white, 0.06 * hr))
        for x in (x1, x2):
            parts.append(path(f"M{x - 0.18 * hr:.1f},{ey + 0.3 * hr:.1f} Q{x:.1f},{ey + 0.4 * hr:.1f} {x + 0.18 * hr:.1f},{ey + 0.3 * hr:.1f}",
                              "none", stroke="#7d7a96", stroke_width=0.04 * hr, stroke_linecap="round"))
        resting = line(mouth_x - 0.13 * hr, my + 0.02 * hr, mouth_x + 0.13 * hr, my + 0.05 * hr, soft, 0.07 * hr)
    elif expression == "sad":
        parts += [eye(x1, 0.2 * hr, 0.1 * hr), eye(x2, 0.2 * hr, 0.1 * hr)]
        brow = lambda xa, ya, xb, yb: line(xa, ya, xb, yb, white, 0.06 * hr)  # noqa: E731
        parts.append(brow(x1 - 0.2 * hr, ey - 0.16 * hr, x1 + 0.2 * hr, ey - 0.38 * hr))
        parts.append(brow(x2 - 0.2 * hr, ey - 0.38 * hr, x2 + 0.2 * hr, ey - 0.16 * hr))
        resting = curve(-0.2, 0.16)
    else:  # neutral
        parts += [eye(x1, 0.2 * hr, 0.1 * hr), eye(x2, 0.2 * hr, 0.1 * hr)]
        resting = line(mouth_x - 0.15 * hr, my, mouth_x + 0.15 * hr, my, soft, 0.07 * hr)
    if expression in ("happy", "sad"):
        blush = "#ff8fa3" if expression == "happy" else "#8fb4ff"
        parts.append(ellipse(x1 - 0.04 * hr, ey + 0.42 * hr, 0.17 * hr, 0.09 * hr, blush, opacity=0.5))
        parts.append(ellipse(x2 + 0.1 * hr, ey + 0.42 * hr, 0.17 * hr, 0.09 * hr, blush, opacity=0.5))
    if mouth > 0.12:  # speaking: an open mouth that widens and narrows with the voice
        parts.append(ellipse(mouth_x, my + 0.06 * hr, (0.1 + 0.07 * mouth) * hr,
                             (0.04 + 0.17 * mouth) * hr, soft))
    else:
        parts.append(resting)
    if glasses:
        for x in (x1, x2):
            parts.append(circle(x, ey, 0.3 * hr, "none", stroke="#e9e9e6", stroke_width=0.05 * hr))
        parts.append(line(x1 + 0.3 * hr, ey, x2 - 0.3 * hr, ey, "#e9e9e6", 0.05 * hr))
    return "".join(parts)


def _held(kind: str | None, H: float, color: str) -> str:
    if kind == "baby":
        cx, top = 0, -0.69 * H
        wrap = rect(cx - 0.05 * H, top, 0.10 * H, 0.17 * H, "#aac4e6", rx=0.04 * H)
        fold = path(
            f"M{cx - 0.05 * H:.1f},{top + 0.09 * H:.1f} Q{cx:.1f},{top + 0.13 * H:.1f} "
            f"{cx + 0.05 * H:.1f},{top + 0.08 * H:.1f}", "none",
            stroke="#d6e4f6", stroke_width=0.006 * H)
        head = circle(cx, top + 0.03 * H, 0.032 * H, BLACK)
        eyes = circle(cx - 0.011 * H, top + 0.03 * H, 0.009 * H, "#f4f4f2") + circle(
            cx + 0.011 * H, top + 0.03 * H, 0.009 * H, "#f4f4f2")
        return wrap + fold + head + eyes
    if kind == "clipboard":
        x, y = 0.045 * H, -0.62 * H
        return (rect(x - 0.005 * H, y, 0.105 * H, 0.14 * H, "#8a6a4a", rx=0.008 * H)
                + rect(x + 0.006 * H, y + 0.012 * H, 0.083 * H, 0.116 * H, "#f4f2ea")
                + "".join(line(x + 0.016 * H, y + (0.04 + 0.025 * i) * H,
                               x + 0.08 * H, y + (0.04 + 0.025 * i) * H, "#9aa1ab", 0.004 * H)
                          for i in range(3)))
    if kind == "book":
        return rect(0.03 * H, -0.60 * H, 0.09 * H, 0.065 * H, color, rx=0.006 * H) + rect(
            0.03 * H, -0.60 * H + 0.052 * H, 0.09 * H, 0.013 * H, lighten(color, 0.7))
    if kind == "mug":
        x, y = 0.05 * H, -0.60 * H
        return (rect(x, y, 0.055 * H, 0.06 * H, "#f4efe6", rx=0.01 * H, stroke="#bdb5a6", stroke_width=0.004 * H)
                + el("path", d=f"M{x + 0.055 * H:.1f},{y + 0.012 * H:.1f} q{0.03 * H:.1f},{0.004 * H:.1f} 0,{0.032 * H:.1f}",
                     fill="none", stroke="#f4efe6", stroke_width=0.008 * H, stroke_linecap="round"))
    if kind == "phone":
        x, y = 0.045 * H, -0.62 * H
        return (rect(x, y, 0.05 * H, 0.09 * H, "#1c1f24", rx=0.008 * H)
                + rect(x + 0.004 * H, y + 0.007 * H, 0.042 * H, 0.076 * H, "#7fc4ff", rx=0.005 * H))
    if kind == "cane":
        x = 0.13 * H
        return (line(x, -0.5 * H, x, -0.02 * H, "#7a5230", 0.014 * H)
                + path(f"M{x:.1f},{-0.5 * H:.1f} q0,{-0.04 * H:.1f} {-0.04 * H:.1f},{-0.04 * H:.1f}", "none", stroke="#7a5230", stroke_width=0.014 * H, stroke_linecap="round"))
    if kind == "umbrella":
        return (line(0.07 * H, -0.62 * H, 0.2 * H, -0.2 * H, "#2b2f36", 0.01 * H)
                + path(f"M{0.05 * H:.1f},{-0.62 * H:.1f} q{0.04 * H:.1f},{-0.1 * H:.1f} {0.13 * H:.1f},{-0.08 * H:.1f} L{0.09 * H:.1f},{-0.6 * H:.1f} Z", "#d64545"))
    if kind == "balloon":
        return (line(0.04 * H, -0.5 * H, 0.14 * H, -1.1 * H, "#cfd6de", 0.004 * H)
                + el("ellipse", cx=0.14 * H, cy=-1.19 * H, rx=0.065 * H, ry=0.085 * H, fill="#e8483c"))
    if kind == "flowers":
        return (line(0.06 * H, -0.54 * H, 0.1 * H, -0.7 * H, "#4f9a4f", 0.012 * H)
                + "".join(circle((0.07 + 0.03 * i) * H, (-0.74 + 0.012 * (i % 2)) * H, 0.022 * H, c) for i, c in enumerate(("#e8588f", "#f6d233", "#e8483c"))))
    if kind == "microphone":
        return line(0.06 * H, -0.58 * H, 0.09 * H, -0.7 * H, "#2b2f36", 0.012 * H) + circle(0.095 * H, -0.72 * H, 0.025 * H, "#8a8f98")
    return ""


def _flat(color: str) -> str:
    return color if color not in (BLACK, "#000000") else "#6b4a2b"


def _head_gear(kind: str | None, hr: float, cy: float, hair_color: str) -> str:
    """Hats, headphones, sunglasses, beard and moustache, drawn in head coordinates."""
    top = cy - hr
    if kind == "tophat":
        return (ellipse(0, top + 0.18 * hr, 0.85 * hr, 0.16 * hr, "#1f2227")
                + rect(-0.52 * hr, top - 0.78 * hr, 1.04 * hr, 0.98 * hr, "#262a30", rx=0.05 * hr)
                + rect(-0.52 * hr, top - 0.08 * hr, 1.04 * hr, 0.2 * hr, "#c0463f"))
    if kind == "beanie":
        return (path(f"M{-1.04 * hr:.1f},{cy - 0.22 * hr:.1f} A{1.04 * hr:.1f},{1.04 * hr:.1f} 0 0 1 {1.04 * hr:.1f},{cy - 0.22 * hr:.1f} Z", "#c0463f")
                + rect(-1.06 * hr, cy - 0.34 * hr, 2.12 * hr, 0.16 * hr, "#9a342d", rx=0.06 * hr) + circle(0, top - 0.06 * hr, 0.22 * hr, "#f0e6d8"))
    if kind == "crown":
        pts = " ".join(f"{x * hr:.1f},{(top + y * hr):.1f}" for x, y in ((-0.6, 0.25), (-0.6, -0.5), (-0.3, -0.1), (0, -0.7), (0.3, -0.1), (0.6, -0.5), (0.6, 0.25)))
        return el("polygon", points=pts, fill="#f2c230", stroke="#b8901a", stroke_width=0.04 * hr) + circle(0, top - 0.5 * hr, 0.07 * hr, "#d64545")
    if kind == "partyhat":
        return (path(f"M{-0.5 * hr:.1f},{top + 0.2 * hr:.1f} L{0.5 * hr:.1f},{top + 0.2 * hr:.1f} L{0.05 * hr:.1f},{top - 1.4 * hr:.1f} Z", "#e8588f")
                + path(f"M{-0.3 * hr:.1f},{top - 0.25 * hr:.1f} L{0.3 * hr:.1f},{top - 0.1 * hr:.1f}", "none", stroke="#f6d233", stroke_width=0.1 * hr)
                + circle(0.05 * hr, top - 1.42 * hr, 0.14 * hr, "#f6d233"))
    if kind == "chefhat":
        return (rect(-0.55 * hr, top - 0.1 * hr, 1.1 * hr, 0.4 * hr, "#f7f7f5") + circle(-0.4 * hr, top - 0.4 * hr, 0.4 * hr, "#f7f7f5")
                + circle(0.4 * hr, top - 0.4 * hr, 0.4 * hr, "#f7f7f5") + circle(0, top - 0.6 * hr, 0.45 * hr, "#f7f7f5"))
    if kind == "wizardhat":
        return (ellipse(0, top + 0.22 * hr, 1.1 * hr, 0.2 * hr, "#3d3a8c")
                + path(f"M{-0.7 * hr:.1f},{top + 0.2 * hr:.1f} L{0.7 * hr:.1f},{top + 0.2 * hr:.1f} L{0.2 * hr:.1f},{top - 1.9 * hr:.1f} Z", "#4b47b0")
                + circle(0.0, top - 0.5 * hr, 0.1 * hr, "#f6d233"))
    if kind == "cowboyhat":
        return (ellipse(0, top + 0.2 * hr, 1.35 * hr, 0.2 * hr, "#8a5c33")
                + path(f"M{-0.7 * hr:.1f},{top + 0.2 * hr:.1f} Q{-0.7 * hr:.1f},{top - 0.7 * hr:.1f} {-0.2 * hr:.1f},{top - 0.5 * hr:.1f} "
                       f"Q{0:.1f},{top - 0.35 * hr:.1f} {0.2 * hr:.1f},{top - 0.5 * hr:.1f} Q{0.7 * hr:.1f},{top - 0.7 * hr:.1f} {0.7 * hr:.1f},{top + 0.2 * hr:.1f} Z", "#a06f3f"))
    if kind == "headphones":
        return (path(f"M{-1.05 * hr:.1f},{cy:.1f} A{1.05 * hr:.1f},{1.15 * hr:.1f} 0 0 1 {1.05 * hr:.1f},{cy:.1f}", "none", stroke="#2b2f36", stroke_width=0.14 * hr)
                + rect(-1.2 * hr, cy - 0.3 * hr, 0.34 * hr, 0.7 * hr, "#c0463f", rx=0.1 * hr) + rect(0.86 * hr, cy - 0.3 * hr, 0.34 * hr, 0.7 * hr, "#c0463f", rx=0.1 * hr))
    if kind == "sunglasses":
        ey = cy - 0.05 * hr
        lens = lambda x: rect(x - 0.28 * hr, ey - 0.17 * hr, 0.56 * hr, 0.34 * hr, "#2b2e35", rx=0.12 * hr, stroke="#e9e9e6", stroke_width=0.05 * hr)  # noqa: E731
        return lens(-0.40 * hr) + lens(0.18 * hr) + line(-0.12 * hr, ey, -0.10 * hr, ey, "#e9e9e6", 0.05 * hr) + line(-0.5 * hr, ey - 0.08 * hr, -0.36 * hr, ey - 0.08 * hr, "#8fa0b8", 0.04 * hr)
    color = _flat(hair_color)
    if kind == "beard":
        return path(f"M{-0.85 * hr:.1f},{cy + 0.25 * hr:.1f} Q{-0.9 * hr:.1f},{cy + 1.2 * hr:.1f} {0:.1f},{cy + 1.25 * hr:.1f} "
                    f"Q{0.9 * hr:.1f},{cy + 1.2 * hr:.1f} {0.85 * hr:.1f},{cy + 0.25 * hr:.1f} Q{0:.1f},{cy + 0.62 * hr:.1f} {-0.85 * hr:.1f},{cy + 0.25 * hr:.1f} Z", color)
    if kind == "moustache":
        return (path(f"M{-0.34 * hr:.1f},{cy + 0.34 * hr:.1f} q{0.17 * hr:.1f},{-0.2 * hr:.1f} {0.34 * hr:.1f},0 q{0.17 * hr:.1f},{0.2 * hr:.1f} {0.34 * hr:.1f},0 "
                     f"q{-0.17 * hr:.1f},{0.1 * hr:.1f} {-0.34 * hr:.1f},{0.0 * hr:.1f} q{-0.17 * hr:.1f},{0.1 * hr:.1f} {-0.34 * hr:.1f},0 Z", color))
    return ""


def _neckwear(kind: str | None, H: float, shoulder_y: float) -> str:
    y = shoulder_y + 0.01 * H
    if kind == "bowtie":
        return path(f"M0,{y:.1f} L{-0.06 * H:.1f},{y - 0.025 * H:.1f} L{-0.06 * H:.1f},{y + 0.025 * H:.1f} Z M0,{y:.1f} L{0.06 * H:.1f},{y - 0.025 * H:.1f} L{0.06 * H:.1f},{y + 0.025 * H:.1f} Z", "#c0463f") + circle(0, y, 0.014 * H, "#9a342d")
    if kind == "tie":
        return path(f"M{-0.016 * H:.1f},{y:.1f} L{0.016 * H:.1f},{y:.1f} L{0.028 * H:.1f},{y + 0.17 * H:.1f} L0,{y + 0.2 * H:.1f} L{-0.028 * H:.1f},{y + 0.17 * H:.1f} Z", "#c0463f")
    if kind == "scarf":
        return rect(-0.105 * H, y - 0.02 * H, 0.21 * H, 0.045 * H, "#d9a02b", rx=0.02 * H) + rect(0.03 * H, y, 0.04 * H, 0.14 * H, "#d9a02b", rx=0.012 * H)
    return ""


def _cape(H: float, shoulder_y: float, hip_y: float) -> str:
    return path(f"M{-0.1 * H:.1f},{shoulder_y:.1f} L{0.1 * H:.1f},{shoulder_y:.1f} L{0.2 * H:.1f},{hip_y + 0.18 * H:.1f} L{-0.2 * H:.1f},{hip_y + 0.18 * H:.1f} Z", "#c0463f")


BUILD_SCALE = {"average": (1.0, 0.115), "tall": (1.14, 0.108), "short": (0.86, 0.12), "kid": (0.62, 0.17), "elder": (0.93, 0.115)}


def draw_character(cv: Canvas, ch: "CharacterSpec", canvas_w: int, canvas_h: int,
                   ground_y: float, motion_phase: float = 0.0,
                   anim: CharAnim | None = None) -> Drawn:
    """Draw one character. `anim` carries per-frame motion; without it, `motion_phase`
    gives a simple bob and lean for callers that only render still keyframes."""
    if anim is None:
        anim = CharAnim(bob=math.sin(motion_phase * math.tau) * 7.0 * ch.scale,
                        lean=math.sin(motion_phase * math.tau) * 1.8)
    body_scale, head_ratio = BUILD_SCALE.get(ch.build, BUILD_SCALE["average"])
    H = min(canvas_h, canvas_w * 0.8) * CHARACTER_HEIGHT * ch.scale * body_scale  # 9:16 keeps people widescreen-sized
    hr = head_ratio * H
    head_cy = -H + hr
    shoulder_y = -0.745 * H
    torso_w, torso_h = 0.19 * H, 0.37 * H
    hip_y = shoulder_y + torso_h

    # Legs: straight when standing, a swinging stride with a lifted foot when walking.
    hip_top, foot_base = hip_y - 0.02 * H, -0.04 * H
    leg_len = foot_base - hip_top
    leg_parts, foot_parts = [], []
    drop = 0.14 * H if anim.seated else 0.0
    for index, sx in enumerate((-1, 1)):
        if anim.seated:  # thigh straight forward from the hip, shin straight down
            hx, hy = sx * 0.045 * H, hip_top + drop
            kx = hx + (0.16 + 0.02 * index) * H
            leg_parts.append(el("polyline", points=f"{hx:.1f},{hy:.1f} {kx:.1f},{hy:.1f} {kx:.1f},{foot_base:.1f}", fill="none",
                                stroke=ch.pants, stroke_width=0.036 * H, stroke_linecap="round", stroke_linejoin="round"))
            foot_parts.append(ellipse(kx + 0.02 * H, foot_base + 0.02 * H, 0.046 * H, 0.02 * H, ch.shoes))
            continue
        swing, lift = 0.0, 0.0
        if anim.walk is not None:
            angle = math.sin((anim.walk + 0.5 * index) * math.tau)
            swing = 0.19 * H * anim.stride * angle
            lift = 0.035 * H * anim.stride * max(0.0, math.cos((anim.walk + 0.5 * index) * math.tau))
        hx = sx * 0.045 * H
        fx, fy = hx + swing, foot_base - lift
        leg_parts.append(line(hx, hip_top, fx, fy, ch.pants, 0.036 * H))
        foot_parts.append(ellipse(fx + sx * 0.005 * H, fy + 0.02 * H, 0.046 * H, 0.02 * H, ch.shoes))
    legs, feet = "".join(leg_parts), "".join(foot_parts)

    r1, r2 = 0.06 * H, 0.03 * H
    x0, y0, w, h = -torso_w / 2, shoulder_y, torso_w, torso_h
    torso = path(
        f"M{x0 + r1:.1f},{y0:.1f} H{x0 + w - r1:.1f} Q{x0 + w:.1f},{y0:.1f} {x0 + w:.1f},{y0 + r1:.1f} "
        f"V{y0 + h - r2:.1f} Q{x0 + w:.1f},{y0 + h:.1f} {x0 + w - r2:.1f},{y0 + h:.1f} "
        f"H{x0 + r2:.1f} Q{x0:.1f},{y0 + h:.1f} {x0:.1f},{y0 + h - r2:.1f} V{y0 + r1:.1f} "
        f"Q{x0:.1f},{y0:.1f} {x0 + r1:.1f},{y0:.1f} Z",
        ch.outfit,
    )
    placket = line(0.03 * H, shoulder_y + 0.05 * H, 0.03 * H, hip_y - 0.03 * H,
                   lighten(ch.outfit, 0.35), 0.008 * H, opacity=0.8)
    neck = rect(-0.013 * H, head_cy + hr * 0.8, 0.026 * H, shoulder_y - head_cy - hr * 0.8 + 0.02 * H, BLACK)

    anchor_y = shoulder_y + 0.03 * H
    pose_r, pose_l = _ARM_POSES[ch.pose]
    arm_r, arm_l = anim.arm_r or pose_r, anim.arm_l or pose_l
    arms = []
    for sign, (ex, ey, hx, hy) in ((1, arm_r), (-1, arm_l)):
        sx = sign * (torso_w / 2 - 0.012 * H)
        pts = f"{sx:.1f},{anchor_y:.1f} {sx + ex * H:.1f},{anchor_y + ey * H:.1f} {sx + hx * H:.1f},{anchor_y + hy * H:.1f}"
        arms.append(el("polyline", points=pts, fill="none", stroke=BLACK, stroke_width=0.024 * H,
                       stroke_linecap="round", stroke_linejoin="round"))
        arms.append(circle(sx + hx * H, anchor_y + hy * H, 0.02 * H, BLACK))

    clip = cv.uid("hc")
    cv.add_def(el("clipPath", circle(0, head_cy, hr), id=clip))
    face = _face(hr, head_cy, ch.skin, anim.expression or ch.expression, ch.accessory == "glasses",
                 anim.mouth, anim.blink).replace("url(#CLIP)", f"url(#{clip})")
    behind_hair, front_hair = _hair(cv, ch.hair, ch.hair_color, hr, head_cy)
    tilt = f"rotate({anim.head_tilt:.2f} 0 {head_cy + hr * 0.9:.1f})"
    hair_back = group(behind_hair, transform=tilt) if behind_hair else ""
    gear = _head_gear(ch.accessory, hr, head_cy, ch.hair_color)
    on_top = ch.accessory in ("tophat", "beanie", "crown", "partyhat", "chefhat", "wizardhat", "cowboyhat", "headphones")
    head = group(face + (front_hair + gear if on_top else gear + front_hair), transform=tilt)

    # The head is drawn as its own groups so it can tilt while the body leans;
    # back hair stays behind the torso.
    cape = _cape(H, shoulder_y, hip_y) if ch.accessory == "cape" else ""
    upper = hair_back + cape + torso + placket + _neckwear(ch.accessory, H, shoulder_y) + neck + "".join(arms) + _held(ch.holding, H, ch.outfit) + head
    body = legs + feet + (group(upper, transform=f"translate(0 {drop:.1f})") if drop else upper)
    body_x = ch.x * canvas_w + anim.dx
    stoop = 6.0 if ch.build == "elder" else 0.0
    transform = f"translate({body_x:.1f},{ground_y + anim.bob:.1f}) rotate({anim.lean + stoop:.2f})"
    if ch.facing == "left":
        transform += " scale(-1,1)"
    return Drawn(
        body=group(body, transform=transform),
        head_x=body_x,
        head_y=ground_y + anim.bob + head_cy + drop,
        head_r=hr,
        top_y=ground_y - H + drop - (0.3 * hr if ch.hair in ("bun",) else 0),
    )
