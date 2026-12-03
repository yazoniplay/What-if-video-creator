"""Round-headed stick-figure characters, drawn from a spec.

All proportions are fractions of the character's height H. The local origin
(0, 0) is the point on the ground under the character; y grows downward, so
the body is drawn at negative y.
"""

from __future__ import annotations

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
}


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


def _face(hr: float, cy: float, skin: str, expression: str, glasses: bool) -> str:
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
        return circle(x, ey, r, white) + circle(x + 0.03 * hr, ey + 0.02 * hr, pupil, BLACK)

    if expression == "happy":
        arc = lambda x: path(  # noqa: E731
            f"M{x - 0.17 * hr:.1f},{ey + 0.06 * hr:.1f} "
            f"Q{x:.1f},{ey - 0.2 * hr:.1f} {x + 0.17 * hr:.1f},{ey + 0.06 * hr:.1f}",
            "none", stroke=white, stroke_width=0.075 * hr, stroke_linecap="round",
        )
        parts += [arc(x1), arc(x2)]
        parts.append(path(
            f"M{mouth_x - 0.2 * hr:.1f},{my - 0.04 * hr:.1f} "
            f"Q{mouth_x:.1f},{my + 0.2 * hr:.1f} {mouth_x + 0.2 * hr:.1f},{my - 0.04 * hr:.1f}",
            "none", stroke=soft, stroke_width=0.07 * hr, stroke_linecap="round"))
    elif expression == "surprised":
        parts += [eye(x1, 0.25 * hr, 0.07 * hr), eye(x2, 0.25 * hr, 0.07 * hr)]
        parts.append(ellipse(mouth_x, my + 0.05 * hr, 0.09 * hr, 0.12 * hr, soft))
    elif expression == "worried":
        parts += [eye(x1, 0.2 * hr, 0.1 * hr), eye(x2, 0.2 * hr, 0.1 * hr)]
        brow = lambda xa, ya, xb, yb: line(xa, ya, xb, yb, white, 0.06 * hr)  # noqa: E731
        parts.append(brow(x1 - 0.2 * hr, ey - 0.2 * hr, x1 + 0.2 * hr, ey - 0.34 * hr))
        parts.append(brow(x2 - 0.2 * hr, ey - 0.34 * hr, x2 + 0.2 * hr, ey - 0.2 * hr))
        parts.append(path(
            f"M{mouth_x - 0.17 * hr:.1f},{my + 0.06 * hr:.1f} "
            f"Q{mouth_x:.1f},{my - 0.1 * hr:.1f} {mouth_x + 0.17 * hr:.1f},{my + 0.06 * hr:.1f}",
            "none", stroke=soft, stroke_width=0.07 * hr, stroke_linecap="round"))
    else:  # neutral
        parts += [eye(x1, 0.2 * hr, 0.1 * hr), eye(x2, 0.2 * hr, 0.1 * hr)]
        parts.append(line(mouth_x - 0.15 * hr, my, mouth_x + 0.15 * hr, my, soft, 0.07 * hr))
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
    return ""


def draw_character(cv: Canvas, ch: "CharacterSpec", canvas_w: int, canvas_h: int,
                   ground_y: float, motion_phase: float = 0.0) -> Drawn:
    H = canvas_h * CHARACTER_HEIGHT * ch.scale
    hr = 0.115 * H
    head_cy = -H + hr
    shoulder_y = -0.745 * H
    torso_w, torso_h = 0.19 * H, 0.37 * H
    hip_y = shoulder_y + torso_h

    legs = "".join(
        line(sx * 0.045 * H, hip_y - 0.02 * H, sx * 0.045 * H, -0.04 * H, ch.pants, 0.036 * H)
        for sx in (-1, 1)
    )
    feet = "".join(
        ellipse(sx * 0.05 * H, -0.02 * H, 0.046 * H, 0.02 * H, ch.shoes) for sx in (-1, 1)
    )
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
    arm_r, arm_l = _ARM_POSES[ch.pose]
    arms = []
    for sign, (ex, ey, hx, hy) in ((1, arm_r), (-1, arm_l)):
        sx = sign * (torso_w / 2 - 0.012 * H)
        pts = f"{sx:.1f},{anchor_y:.1f} {sx + ex * H:.1f},{anchor_y + ey * H:.1f} {sx + hx * H:.1f},{anchor_y + hy * H:.1f}"
        arms.append(el("polyline", points=pts, fill="none", stroke=BLACK, stroke_width=0.024 * H,
                       stroke_linecap="round", stroke_linejoin="round"))
        arms.append(circle(sx + hx * H, anchor_y + hy * H, 0.02 * H, BLACK))

    clip = cv.uid("hc")
    cv.add_def(el("clipPath", circle(0, head_cy, hr), id=clip))
    face = _face(hr, head_cy, ch.skin, ch.expression, ch.accessory == "glasses").replace(
        "url(#CLIP)", f"url(#{clip})")
    behind_hair, front_hair = _hair(cv, ch.hair, ch.hair_color, hr, head_cy)

    body = (behind_hair + legs + feet + torso + placket + neck + "".join(arms)
            + _held(ch.holding, H, ch.outfit) + face + front_hair)
    # A gentle, continuous idle/walking cycle. Each rendered keyframe uses a
    # different phase; the video encoder interpolates between them.
    import math
    bob = math.sin(motion_phase * math.tau) * 7.0 * ch.scale
    lean = math.sin(motion_phase * math.tau) * 1.8
    transform = (
        f"translate({ch.x * canvas_w:.1f},{ground_y + bob:.1f}) "
        f"rotate({lean:.2f})"
    )
    if ch.facing == "left":
        transform += " scale(-1,1)"
    return Drawn(
        body=group(body, transform=transform),
        head_x=ch.x * canvas_w,
        head_y=ground_y + bob + head_cy,
        head_r=hr,
        top_y=ground_y - H - (0.3 * hr if ch.hair in ("bun",) else 0),
    )
