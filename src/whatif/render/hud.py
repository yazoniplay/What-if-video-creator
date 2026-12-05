"""Screen overlays: the title card and the stats box."""

from __future__ import annotations

import textwrap

from whatif.render.anim import clamp, ease_in_out, ease_out
from whatif.render.compose import FONT, HEIGHT, LABEL_BG, WIDTH
from whatif.render.spec import TrackerSpec
from whatif.render.svg import LIME, el, group, rect

TITLE_LENGTH = 3.4      # seconds on screen
TITLE_IN, TITLE_OUT = 0.45, 0.5
TITLE_WRAP = 24         # characters per line
COUNT_SECONDS = 2.4     # how long a number takes to roll to its new value

# unit -> (the unit it is also shown in, factor)
DERIVED = {
    "seconds": ("minutes", 1 / 60), "minutes": ("hours", 1 / 60), "hours": ("days", 1 / 24),
    "days": ("hours", 24), "weeks": ("days", 7), "months": ("days", 30), "years": ("days", 365),
}


def title_lines(text: str) -> list[str]:
    text = " ".join(text.split())
    count = max(1, -(-len(text) // TITLE_WRAP))        # lines needed
    width = -(-len(text) // count) + 4                  # balanced, so no one-word last line
    return textwrap.wrap(text, width, break_long_words=False)[:3] or [""]


def title_svg(text: str, t: float, duration: float = TITLE_LENGTH) -> str:
    """Dim the scene and pop the title in, hold it, then fade it out."""
    if t < 0 or t >= duration:
        return ""
    appear = ease_out(t / TITLE_IN)
    fade = clamp((duration - t) / TITLE_OUT)
    alpha = min(appear, fade)
    lines = title_lines(text)
    size = 132 if len(lines) <= 2 else 104
    gap = size * 1.12
    top = HEIGHT / 2 - gap * (len(lines) - 1) / 2 - 20
    scale = 0.9 + 0.1 * appear
    body = "".join(
        el("text", ln, x=WIDTH / 2, y=top + i * gap, font_size=size, font_family=FONT, font_weight="800",
           text_anchor="middle", fill="#ffffff", stroke="#0a0d0e", stroke_width=14, stroke_linejoin="round",
           paint_order="stroke", xml_space="preserve")
        for i, ln in enumerate(lines))
    bar_w = 520 * ease_out((t - 0.15) / 0.6)
    bar = rect(WIDTH / 2 - bar_w / 2, top + gap * (len(lines) - 1) + 52, bar_w, 12, LIME, rx=6)
    card = group(body + bar, transform=f"translate({WIDTH / 2} {HEIGHT / 2}) scale({scale:.3f}) translate({-WIDTH / 2} {-HEIGHT / 2})")
    return group(rect(0, 0, WIDTH, HEIGHT, "#05080a", opacity=0.62 * alpha) + group(card, opacity=alpha))


def _fmt(value: float) -> str:
    return f"{value:,.0f}" if value >= 10 or abs(value - round(value)) < 0.05 else f"{value:,.1f}"


def tracker_value(tracker: TrackerSpec, t: float, beat_length: float | None = None) -> float:
    """Rolls from start to end across the whole beat (so it is always visibly ticking),
    reaching the end a little before the beat does."""
    span = max(COUNT_SECONDS, (beat_length or COUNT_SECONDS) - 0.6)
    k = clamp((t - 0.3) / span)
    return tracker.start + (tracker.end - tracker.start) * (k if beat_length else ease_in_out(k))


def tracker_svg(tracker: TrackerSpec, t: float, beat_length: float | None = None) -> str:
    """Stats box, top-left: the headline number rolling up, plus the same time in a second unit."""
    value = tracker_value(tracker, t, beat_length)
    other = DERIVED.get(tracker.unit)
    x, y, w = 56, 56, 430
    rows = 2 if other else 1
    h = 84 + rows * 86
    box = rect(x, y, w, h, LABEL_BG, rx=16, stroke=LIME, stroke_width=4, opacity=0.94)
    label = el("text", tracker.label, x=x + 28, y=y + 46, font_size=27, font_family=FONT, font_weight="700",
               fill=LIME, letter_spacing=1)
    number = el("text", _fmt(value), x=x + 28, y=y + 120, font_size=76, font_family=FONT, font_weight="800", fill="#ffffff")
    unit_x = x + 28 + 44 * len(_fmt(value)) + 16
    unit = el("text", tracker.unit, x=unit_x, y=y + 120, font_size=30, font_family=FONT, font_weight="600", fill="#9fb3b5")
    out = box + label + number + unit
    if other:
        name, factor = other
        out += rect(x + 28, y + 140, w - 56, 2, "#2f4a4e")
        out += el("text", _fmt(value * factor), x=x + 28, y=y + 206, font_size=52, font_family=FONT, font_weight="700", fill="#dfeaea")
        out += el("text", name, x=x + 28 + 31 * len(_fmt(value * factor)) + 14, y=y + 206, font_size=26,
                  font_family=FONT, font_weight="600", fill="#9fb3b5")
    return group(out)


CHAPTER_LENGTH = 2.8
CHAPTER_WRAP = 30


def chapter_svg(number: int, heading: str, t: float, duration: float = CHAPTER_LENGTH) -> str:
    """A dark band sweeps in from the left with the chapter name, holds, then sweeps out."""
    if t < 0 or t >= duration:
        return ""
    slide_in, slide_out = ease_out(t / 0.45), ease_in_out((t - (duration - 0.45)) / 0.45)
    shift = -WIDTH * (1 - slide_in) - WIDTH * slide_out
    lines = textwrap.wrap(" ".join(heading.split()), CHAPTER_WRAP, break_long_words=False)[:2] or [""]
    band_h = 150 + 92 * len(lines)
    top = HEIGHT / 2 - band_h / 2
    body = rect(0, top, WIDTH, band_h, "#0b1214", opacity=0.9) + rect(0, top, WIDTH, 8, LIME) + rect(0, top + band_h - 8, WIDTH, 8, LIME)
    body += el("text", f"CHAPTER {number}", x=120, y=top + 84, font_size=40, font_family=FONT, font_weight="700",
               fill=LIME, letter_spacing=4)
    body += "".join(el("text", ln, x=120, y=top + 84 + 96 * (i + 1), font_size=84, font_family=FONT, font_weight="800",
                       fill="#ffffff", xml_space="preserve") for i, ln in enumerate(lines))
    return group(body, transform=f"translate({shift:.1f} 0)")
