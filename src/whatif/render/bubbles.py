"""Thought and speech bubbles that pop up beside a character's head."""

from __future__ import annotations

import math

from whatif.render.anim import clamp, ease_out
from whatif.render.compose import FONT
from whatif.render.svg import circle, el, ellipse, group, path

# pose or expression -> (kind, text). A "z" bubble floats sleepy Zs instead of a cloud.
BY_POSE = {"think": ("thought", "?"), "shrug": ("thought", "?"), "laugh": ("speech", "HA HA"),
           "cheer": ("speech", "YES!"), "cry": ("thought", "...")}
BY_EXPRESSION = {"tired": ("z", "Z"), "surprised": ("speech", "!?")}


def bubble_for(pose: str, expression: str) -> tuple[str, str] | None:
    return BY_POSE.get(pose) or BY_EXPRESSION.get(expression)


def bubble_svg(kind: str, text: str, x: float, head_y: float, head_r: float, t: float, facing_right: bool) -> str:
    """`x, head_y` is the head centre; `t` is seconds into the beat (the bubble pops in after 0.5 s)."""
    pop = ease_out((t - 0.5) / 0.35)
    if pop <= 0:
        return ""
    r = head_r
    side = 1 if facing_right else -1
    bob = 5 * math.sin(t * 2.2)
    if kind == "z":
        out = ""
        for i in range(3):  # three Zs drift up and fade, staggered
            k = (t * 0.45 + i / 3) % 1.0
            out += el("text", "Z", x=x + side * (r * 1.1 + k * r * 1.1) + i * 8, y=head_y - r * (0.9 + k * 1.9),
                      font_size=r * (0.55 + 0.35 * k), font_family=FONT, font_weight="800", fill="#cdd8ff",
                      opacity=(1 - k) * pop, stroke="#262552", stroke_width=r * 0.08, paint_order="stroke")
        return group(out)
    cx, cy = x + side * r * 2.3, head_y - r * 1.9 + bob
    w, h = max(r * 1.7, len(text) * r * 0.5 + r), r * 1.35
    body = ellipse(cx, cy, w / 2, h / 2, "#ffffff", stroke="#1b1f24", stroke_width=r * 0.08)
    if kind == "thought":
        body += circle(cx - side * (w * 0.3), cy + h * 0.78, r * 0.17, "#ffffff", stroke="#1b1f24", stroke_width=r * 0.06)
        body += circle(cx - side * (w * 0.45), cy + h * 1.15, r * 0.1, "#ffffff", stroke="#1b1f24", stroke_width=r * 0.05)
    else:  # speech: a tail towards the head
        tx = cx - side * w * 0.3
        body += path(f"M{tx - r * 0.2:.1f},{cy + h * 0.4:.1f} L{tx - side * r * 0.5:.1f},{cy + h * 0.95:.1f} L{tx + r * 0.25:.1f},{cy + h * 0.45:.1f} Z",
                     "#ffffff", stroke="#1b1f24", stroke_width=r * 0.06)
        body += ellipse(cx, cy, w / 2 - r * 0.05, h / 2 - r * 0.05, "#ffffff")
    body += el("text", text, x=cx, y=cy + r * 0.32, font_size=r * 0.9, font_family=FONT, font_weight="800",
               text_anchor="middle", fill="#1b1f24")
    return group(body, transform=f"translate({cx:.1f} {cy:.1f}) scale({0.6 + 0.4 * clamp(pop):.3f}) translate({-cx:.1f} {-cy:.1f})",
                 opacity=pop)
