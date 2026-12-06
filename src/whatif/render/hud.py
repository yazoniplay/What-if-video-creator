"""Screen overlays: the title card and the stats box."""

from __future__ import annotations

import textwrap

from whatif.render.anim import clamp, ease_in_out, ease_out
from whatif.render.compose import FONT, HEIGHT, LABEL_BG, WIDTH
from whatif.render.spec import HotbarSpec, OverlaySpec, TrackerSpec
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
    if other and value * other[1] < 1:  # "0.8 days" next to "18 hours" adds nothing
        other = None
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
        if round(value * factor, 1) == 1 and name.endswith("s"):
            name = name[:-1]  # "1 day", not "1 days"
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


SLOT = 74               # px per hotbar slot
SLOT_POP = 0.12         # seconds between slots appearing
# Flat pixel-style icons drawn on a 12x12 grid; "." is empty. Original art, one character per colour.
_PALETTE = {"g": "#5fa33a", "d": "#7a5230", "s": "#8a8f93", "S": "#5d6266", "w": "#b58a4f", "W": "#8a6234",
            "r": "#b5523b", "R": "#8c3c2b", "c": "#bfe8f2", "y": "#e3d28a", "b": "#3f7fd6", "B": "#2a5aa6",
            "k": "#3a3a3a", "o": "#e8962e", "Y": "#f5d34a", "e": "#4fd6c4", "E": "#2a9e8f", "a": "#d83a3a",
            "p": "#9a5fd6", "t": "#e9e1c4", "n": "#6b4a2b"}
_FULL = lambda c: [c * 12] * 12
_ICONS = {
    "grass": ["g" * 12] * 3 + ["dgdgdgdgdgdg"] + ["d" * 12] * 8,
    "dirt": _FULL("d"), "stone": ["sssSssssssSs", "ssssssSsssss", "SsssssssSsss", "sssssSssssss", "ssSssssssSss", "ssssssSsssss"] * 2, "sand": _FULL("y"),
    "wood": ["wwWwwWwwWwww"] * 12, "brick": ["rrrRrrrrRrrr", "RRRRRRRRRRRR"] * 6,
    "glass": ["cccccccccccc"] + ["c" + "." * 10 + "c"] * 10 + ["cccccccccccc"],
    "water": _FULL("b")[:3] + ["bBbbBbbBbbBb"] * 9,
    "sword": ["..........ss", ".........ss.", "........ss..", ".......ss...", "s.....ss....", "ss...ss.....",
              ".ss.ss......", "..sss.......", "...ww.......", "..wW........", ".nn.........", "nn.........."],
    "pickaxe": ["..ssssss....", ".ss....ss...", "ss......s...", "s.......s...", "........ws..", ".......ww...",
                "......ww....", ".....ww.....", "....ww......", "...ww.......", "..ww........", "..w........."],
    "axe": ["....sss.....", "...ssss.....", "..sssss.....", "..sssws.....", "...ssw......", "....w.......",
            "....w.......", "...w........", "...w........", "..w.........", "..w.........", ".w.........."],
    "shovel": ["........ss..", ".......ssss.", ".......ssss.", "........ss..", ".......w....", "......w.....",
               ".....w......", "....w.......", "...w........", "..w.........", ".w..........", "w..........."],
    "torch": ["....YY......", "...YooY.....", "...YooY.....", "....YY......", "....nn......", "....nn......",
              "....nn......", "....nn......", "....nn......", "....nn......", "....nn......", "....nn......"],
    "apple": ["......g.....", ".....nn.....", "..aaaanaaa..", ".aaaaaaaaaa.", "aaaaaaaaaaaa", "aaaaaaaaaaaa",
              "aaaaaaaaaaaa", "aaaaaaaaaaaa", ".aaaaaaaaaa.", ".aaaaaaaaaa.", "..aaaaaaaa..", "....aaaa...."],
    "bread": ["............", "............", "...oooooo...", "..oYYYYYYo..", ".oYYoYYoYYo.", ".oYYYYYYYYo.",
              ".oYYYYYYYYo.", ".ooooooooooo", "............", "............", "............", "............"],
    "bucket": ["............", ".s........s.", ".s........s.", "..ssssssss..", "..sbbbbbbs..", "..ssssssss..",
               "...s....s...", "...s....s...", "...ssssss...", "............", "............", "............"],
    "chest": ["............", "..wwwwwwww..", ".wWWWWWWWWw.", ".wwwwyywwww.", ".wWWWyyWWWw.", ".wwwwwwwwww.",
              ".wWWWWWWWWw.", ".wwwwwwwwww.", ".WWWWWWWWWW.", "............", "............", "............"],
    "gem": ["............", "....eeee....", "..eeEEEEee..", ".eeEEEEEEee.", "eeeEEEEEEeee", ".eeeEEEEeee.",
            "..eeeEEeee..", "...eeeeee...", "....eeee....", ".....ee.....", "............", "............"],
    "bow": ["..nn........", "..n.t.......", ".n...t......", ".n....t.....", ".n.....t....", ".n.....t....",
            ".n....t.....", ".n...t......", "..n.t.......", "..nn........", "............", "............"],
    "potion": ["....kk......", "....tt......", "....tt......", "...pppp.....", "..pppppp....", ".pppppppp...",
               ".pppppppp...", ".pppppppp...", "..pppppp....", "...pppp.....", "............", "............"],
    "map": ["............", ".tttttttttt.", ".tgggtttbbt.", ".tgggtttbbt.", ".ttttdddttt.", ".tbbtdddttt.",
            ".tbbttttggt.", ".tttttttggt.", ".tttttttttt.", "............", "............", "............"],
}


def _icon(name: str, x: float, y: float, size: float) -> str:
    rows, cell, out = _ICONS[name], size / 12, ""
    for r, row in enumerate(rows):
        run = None
        for c, ch in enumerate(row + "."):
            if run and (ch != run[0]):
                out += rect(x + run[1] * cell, y + r * cell, (c - run[1]) * cell + 0.6, cell + 0.6, _PALETTE[run[0]])
                run = None
            if ch != "." and not run:
                run = (ch, c)
    return out


def hotbar_svg(hotbar: HotbarSpec, t: float) -> str:
    """A generic game hotbar, top right: slots pop in left to right, the selected slot is outlined."""
    n = len(hotbar.items)
    width = n * SLOT + 12
    x0, y0 = WIDTH - 56 - width, 56
    out = rect(x0, y0, width, SLOT + 12, "#1b1d1f", rx=6, stroke="#000", stroke_width=4, opacity=0.9)
    if hotbar.label:
        out += el("text", hotbar.label, x=x0 + width, y=y0 + SLOT + 52, font_size=26, font_family=FONT,
                  font_weight="700", text_anchor="end", fill="#fff", stroke="#0a0d0e", stroke_width=7,
                  stroke_linejoin="round", paint_order="stroke")
    for i, name in enumerate(hotbar.items):
        sx, sy = x0 + 6 + i * SLOT, y0 + 6
        out += rect(sx + 2, sy + 2, SLOT - 4, SLOT - 4, "#8b8b8b", stroke="#373737", stroke_width=3)
        if name:
            pop = clamp((t - i * SLOT_POP) / 0.25)
            if pop > 0:
                size = (SLOT - 22) * ease_out(pop)
                out += _icon(name, sx + SLOT / 2 - size / 2, sy + SLOT / 2 - size / 2, size)
    sel = hotbar.selected if hotbar.selected < n else 0
    out += rect(x0 + 6 + sel * SLOT - 2, y0 + 4, SLOT + 4, SLOT + 4, "none", stroke="#ffffff", stroke_width=6)
    return group(out)


OVERLAY_LENGTH = 3.4
OVERLAY_START = 0.5     # seconds into the beat
OVERLAY_WRAP = 34
_OVERLAY_TAG = {"stat": "BY THE NUMBERS", "fact": "GOOD TO KNOW", "time": "", "place": "LOCATION"}


def overlay_svg(overlay: OverlaySpec, t: float, beat_length: float | None = None) -> str:
    """A callout that drops in at the top centre, holds, and lifts away. Time skips are bigger and plainer."""
    length = min(OVERLAY_LENGTH, max(1.6, (beat_length or OVERLAY_LENGTH) - OVERLAY_START - 0.3))
    local = t - OVERLAY_START
    if local < 0 or local >= length:
        return ""
    drop = ease_out(local / 0.4) * (1 - ease_in_out((local - (length - 0.4)) / 0.4))
    if drop <= 0.01:
        return ""
    big = overlay.kind in ("time", "stat")
    lines = textwrap.wrap(overlay.text, 22 if big else OVERLAY_WRAP, break_long_words=False)[:2] or [""]
    size = 72 if big else 44
    tag = _OVERLAY_TAG[overlay.kind]
    w = min(1100, max(420, int(max(len(ln) for ln in lines) * size * 0.56) + 90))
    h = 34 + (44 if tag else 0) + len(lines) * size * 1.15
    x, y = WIDTH / 2 - w / 2, 48
    body = rect(x, y, w, h, LABEL_BG, rx=16, stroke=LIME, stroke_width=4, opacity=0.95)
    top = y + 30
    if tag:
        body += el("text", tag, x=WIDTH / 2, y=top + 14, font_size=24, font_family=FONT, font_weight="700",
                   fill=LIME, text_anchor="middle", letter_spacing=3)
        top += 44
    body += "".join(el("text", ln, x=WIDTH / 2, y=top + size * 0.88 + i * size * 1.15, font_size=size, font_family=FONT,
                       font_weight="800", fill="#ffffff", text_anchor="middle", xml_space="preserve")
                    for i, ln in enumerate(lines))
    return group(body, transform=f"translate(0 {(drop - 1) * (h + 60):.1f})", opacity=min(1.0, drop * 1.5))
