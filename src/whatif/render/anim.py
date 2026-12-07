"""Motion for characters and camera: pure functions of time.

Everything here maps (character, seconds since the beat began) to a CharAnim,
so any frame can be rendered on its own and the result is reproducible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from whatif.render.characters import _ARM_POSES, SEATED_REST, CharAnim, Joints

TAU = math.tau
ENTRY_START = 0.15        # seconds before a new arrival starts walking
ENTRY_SPEED = 800.0       # px per second while walking in
ENTRY_MIN = 0.7
STRIDES_PER_SECOND = 2.2
POSE_SETTLE = 0.5         # seconds to blend from standing into the beat's pose
BLINK_LENGTH = 0.13


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease_out(k: float) -> float:
    return 1.0 - (1.0 - clamp(k)) ** 3


def ease_in_out(k: float) -> float:
    k = clamp(k)
    return k * k * (3.0 - 2.0 * k)


def _mix(a: Joints, b: Joints, k: float) -> Joints:
    return tuple(x + (y - x) * k for x, y in zip(a, b))  # type: ignore[return-value]


def _add(joints: Joints, ex: float = 0, ey: float = 0, hx: float = 0, hy: float = 0) -> Joints:
    return (joints[0] + ex, joints[1] + ey, joints[2] + hx, joints[3] + hy)


def blinking(t: float, seed: int) -> bool:
    period = 2.6 + (seed % 5) * 0.37
    return (t + seed * 0.71) % period < BLINK_LENGTH


def mouth_level(t: float, seed: int) -> float:
    """Open/close cycle roughly at syllable rate, never fully static."""
    wave = 0.5 + 0.5 * math.sin(TAU * 5.3 * t + seed)
    wobble = 0.5 + 0.5 * math.sin(TAU * 2.1 * t + seed * 1.7)
    return clamp(0.18 + 0.82 * wave * (0.55 + 0.45 * wobble))


@dataclass(frozen=True)
class Entrance:
    start_dx: float  # offset in px at the moment the beat begins (off-screen)
    duration: float


def entrance_for(x_fraction: float, width: int, margin: float = 220.0) -> Entrance:
    """Arrive from the nearer edge of the screen."""
    x = x_fraction * width
    start = -(x + margin) if x_fraction < 0.5 else (width - x + margin)
    return Entrance(start, max(ENTRY_MIN, abs(start) / ENTRY_SPEED))


def _arms(pose: str, t: float, settle_from: float, talking: bool, seed: int,
          seated: bool = False) -> tuple[Joints, Joints]:
    stand_r, stand_l = _ARM_POSES["stand"]
    if seated and pose in ("stand", "hold", "write"):
        stand_r, stand_l = SEATED_REST
    pose_r, pose_l = (stand_r, stand_l) if (seated and pose == "stand") else _ARM_POSES[pose]
    k = ease_in_out((t - settle_from) / POSE_SETTLE)
    right, left = _mix(stand_r, pose_r, k), _mix(stand_l, pose_l, k)

    sway = math.sin(TAU * 0.45 * t + seed)
    if pose == "wave":
        beat = math.sin(TAU * 2.4 * t)
        right = _add(right, 0.02 * beat, 0.0, 0.07 * beat, 0.025 * math.cos(TAU * 2.4 * t))
    elif pose == "hands_on_head":
        shake = math.sin(TAU * 8.0 * t)
        right, left = _add(right, hx=0.004 * shake), _add(left, hx=-0.004 * shake)
    elif pose == "point":
        right = _add(right, hy=0.012 * math.sin(TAU * 1.2 * t))
    elif pose == "clap":
        c = 0.5 + 0.5 * math.sin(TAU * 3.2 * t + seed)  # hands part and meet
        right, left = _add(right, hx=0.07 * (1 - c), hy=-0.02 * c), _add(left, hx=-0.07 * (1 - c), hy=-0.02 * c)
    elif pose in ("jump", "cheer"):
        pump = math.sin(TAU * (1.4 if pose == "jump" else 2.0) * t + seed)
        right, left = _add(right, hy=0.05 * pump, ey=0.03 * pump), _add(left, hy=0.05 * pump, ey=0.03 * pump)
    elif pose == "dance":
        a = math.sin(TAU * 1.6 * t + seed)
        right, left = _add(right, hy=-0.12 * a, ey=-0.05 * a), _add(left, hy=0.12 * a, ey=0.05 * a)
    elif pose == "shrug":
        up = 0.5 + 0.5 * math.sin(TAU * 0.9 * t)
        right, left = _add(right, ey=-0.04 * up, hy=-0.05 * up), _add(left, ey=-0.04 * up, hy=-0.05 * up)
    elif pose == "think":
        right = _add(right, hy=0.012 * math.sin(TAU * 0.8 * t))
    elif pose == "raise_hand":
        right = _add(right, hx=0.012 * math.sin(TAU * 1.3 * t + seed))
    elif pose == "laugh":
        s2 = math.sin(TAU * 6.0 * t)
        right, left = _add(right, hy=0.012 * s2), _add(left, hy=0.012 * s2)
    elif pose == "cry":
        s2 = math.sin(TAU * 4.0 * t)
        right, left = _add(right, hx=0.006 * s2), _add(left, hx=-0.006 * s2)
    elif pose == "write":
        right = _add(right, hx=0.03 * math.sin(TAU * 2.6 * t), hy=0.01 * math.sin(TAU * 5.2 * t))
    elif pose == "hold":
        right, left = _add(right, ey=0.004 * sway, hy=0.006 * sway), _add(left, ey=0.004 * sway, hy=0.006 * sway)
    else:
        right, left = _add(right, 0.004 * sway, 0.004 * sway, 0.006 * sway, 0.006 * sway), _add(
            left, -0.004 * sway, 0.004 * sway, -0.006 * sway, 0.006 * sway)

    if talking and pose in ("stand", "arms_out", "point"):
        # Emphasis gesture: the nearer hand lifts and falls with the speech rhythm.
        lift = 0.5 + 0.5 * math.sin(TAU * 1.7 * t + seed)
        right = _add(right, ex=0.025 * lift, ey=-0.05 * lift, hx=0.035 * lift, hy=-0.11 * lift)
    return right, left


def character_anim(*, pose: str, scale: float, x_fraction: float, width: int, t: float,
                   entrance: Entrance | None, talking: bool, seed: int, seated: bool = False) -> CharAnim:
    """State of one character `t` seconds into its beat."""
    dx, walk, stride = 0.0, None, 1.0
    settle_from = 0.0
    if entrance is not None:
        progress = clamp((t - ENTRY_START) / entrance.duration)
        dx = entrance.start_dx * (1.0 - ease_out(progress))
        settle_from = ENTRY_START + entrance.duration
        if 0.0 < progress < 1.0:
            walk = (t - ENTRY_START) * STRIDES_PER_SECOND
            stride = clamp((1.0 - progress) * 4.0)  # settle into a stop
    breathe = 3.0 * scale * math.sin(TAU * 0.55 * t + seed)
    step = 6.0 * scale * abs(math.sin((walk or 0.0) * math.pi)) if walk is not None else 0.0
    arm_r, arm_l = _arms(pose, t, settle_from, talking, seed, seated)
    if walk is not None:  # arms swing with the stride rather than holding the pose
        swing = 0.05 * stride * math.sin(walk * TAU)
        stand_r, stand_l = _ARM_POSES["stand"]
        arm_r, arm_l = _add(stand_r, hx=swing, ex=swing * 0.5), _add(stand_l, hx=-swing, ex=-swing * 0.5)
    lean, shake, expression = 0.6 * math.sin(TAU * 0.3 * t + seed), 0.0, None
    if walk is None and not seated:
        if pose in ("jump", "cheer"):
            rate = 1.4 if pose == "jump" else 2.0
            hop = abs(math.sin(math.pi * rate * t + seed)) ** 0.8
            step = (70.0 if pose == "jump" else 28.0) * scale * hop
        elif pose == "dance":
            lean = 5.0 * math.sin(TAU * 0.8 * t + seed)
            step = 9.0 * scale * abs(math.sin(TAU * 1.6 * t + seed))
        elif pose == "clap":
            step = 3.0 * scale * abs(math.sin(TAU * 1.6 * t + seed))
    if pose == "laugh":
        shake = 3.0 * scale * math.sin(TAU * 7.0 * t)
        expression = "happy"
    elif pose == "cry":
        shake = 1.5 * scale * math.sin(TAU * 4.0 * t)
        expression = "worried"
    return CharAnim(
        dx=dx + shake, bob=breathe - step, lean=lean, seated=seated, expression=expression,
        arm_r=arm_r, arm_l=arm_l, walk=walk, stride=stride,
        mouth=mouth_level(t, seed) if talking else 0.0,
        blink=blinking(t, seed),
        head_tilt=(3.0 * math.sin(TAU * 1.1 * t + seed)) if talking else 1.2 * math.sin(TAU * 0.35 * t + seed),
    )


def camera_box(t: float, duration: float, beat_index: int, focus_x: float,
               width: int, height: int) -> tuple[float, float, float, float]:
    """Crop window (left, top, right, bottom) for a slow push-in or pull-out."""
    z0, z1 = (1.0, 1.07) if beat_index % 2 == 0 else (1.07, 1.0)
    z = z0 + (z1 - z0) * ease_in_out(t / max(duration, 0.001))
    view_w, view_h = width / z, height / z
    pull = (z - 1.0) / 0.07 if z > 1.0 else 0.0
    cx = width / 2 + (focus_x * width - width / 2) * 0.3 * pull
    cy = height / 2 + height * 0.02 * pull
    left = clamp(cx - view_w / 2, 0, width - view_w)
    top = clamp(cy - view_h / 2, 0, height - view_h)
    return left, top, left + view_w, top + view_h


# Framing: zoom level and the point on the character the camera centres on, as a
# fraction of the character's height above the ground.
_FRAMING = {
    "medium": (1.9, 2.05, 0.55),
    "closeup": (3.4, 3.75, 0.87),
    "feet": (3.0, 3.25, 0.10),
}


def shot_box(framing: str, t: float, duration: float, shot_index: int, target_xy: tuple[float, float] | None,
             char_height: float, width: int, height: int) -> tuple[float, float, float, float]:
    """Crop window for a shot. Wide shots drift in or out; others hold a character."""
    k = ease_in_out(t / max(duration, 0.001))
    tall = 1.7 if height > width else 1.0  # portrait frames crop in so people fill the width
    if framing == "wide" or target_xy is None:
        z0, z1 = (1.0, 1.07) if shot_index % 2 == 0 else (1.07, 1.0)
        z = z0 + (z1 - z0) * k
        cx, cy = width / 2, height * (0.6 if tall > 1 else 0.5)
        tall = 1.1 if tall > 1 else 1.0  # wide shots keep the whole cast in a portrait frame
        if target_xy is not None:
            cx += (target_xy[0] - cx) * 0.2
    else:
        z0, z1, up = _FRAMING[framing]
        z = z0 + (z1 - z0) * k
        cx = target_xy[0] + 12.0 * (k - 0.5) * (1 if shot_index % 2 == 0 else -1)
        cy = target_xy[1] - up * char_height
    z *= tall
    view_w, view_h = width / z, height / z
    left = clamp(cx - view_w / 2, 0, width - view_w)
    top = clamp(cy - view_h / 2, 0, height - view_h)
    return left, top, left + view_w, top + view_h
