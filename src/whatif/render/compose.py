"""Compose a full frame from a SceneSpec and rasterize it with rsvg-convert."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from whatif.render.backgrounds import FLOOR, draw_ambient, draw_background
from whatif.render.characters import draw_character, Drawn
from whatif.render.spec import SceneSpec
from whatif.render.svg import LIME, Canvas, circle, el, group, line, rect

# Frame size. WHATIF_VERTICAL=1 (set by `--vertical`) renders 9:16 for Shorts/Reels/TikTok.
# It is read at import time because every render module binds these names once.
VERTICAL = os.environ.get("WHATIF_VERTICAL", "") not in ("", "0")
WIDTH, HEIGHT = (1080, 1920) if VERTICAL else (1920, 1080)
FONT = "Poppins, Montserrat, DejaVu Sans, sans-serif"
LABEL_BG = "#19282b"


class RenderError(RuntimeError):
    pass


def _label(cv: Canvas, text: str, d: Drawn, avoid_top: float) -> str:
    size = 30
    w = len(text) * size * 0.68 + 44
    h = size + 22
    x = min(max(d.head_x - w / 2, 20), WIDTH - w - 20)
    y = max(d.top_y - 120 - h, avoid_top)
    anchor_y = d.head_y - d.head_r - 8
    leader = line(d.head_x, y + h, d.head_x, anchor_y, LIME, 3,
                  stroke_dasharray="2 9")
    box = rect(x, y, w, h, LABEL_BG, rx=10, stroke=LIME, stroke_width=3)
    label = el("text", text, x=x + w / 2, y=y + h / 2 + size * 0.36, fill=LIME, font_size=size,
               font_family=FONT, font_weight="700", text_anchor="middle", letter_spacing=1.5)
    return leader + box + label


def _wrap(text: str, max_chars: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        if current and len(current) + 1 + len(word) > max_chars:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines


def _caption(text: str, highlight: str) -> str:
    if not text:
        return ""
    size = 46
    lines = _wrap(text, 58)[:4]
    hl = highlight.strip().lower().strip(".,!?\"'")
    out = []
    base_y = HEIGHT - 48 - (len(lines) - 1) * size * 1.15
    for i, ln in enumerate(lines):
        spans = []
        for word in ln.split():
            hit = bool(hl) and word.lower().strip(".,!?\"'") in hl.split()
            spans.append(el("tspan", word + " ", fill=LIME if hit else "#ffffff"))
        out.append(el("text", "".join(spans), x=WIDTH / 2, y=base_y + i * size * 1.15,
                      font_size=size, font_family=FONT, font_weight="700", text_anchor="middle",
                      stroke="#0a0d0e", stroke_width=9, stroke_linejoin="round", paint_order="stroke",
                      xml_space="preserve"))
    return "".join(out)


def counter_value(counter, t: float) -> float:
    """Counts up over ~1.8 s starting 0.3 s into the beat, easing to a stop."""
    k = min(1.0, max(0.0, (t - 0.3) / 1.8))
    return counter.start + (counter.end - counter.start) * (1.0 - (1.0 - k) ** 3)


def counter_svg(counter, t: float) -> str:
    value = counter_value(counter, t)
    whole = counter.start == int(counter.start) and counter.end == int(counter.end)
    shown = f"{round(value):,}" if whole else f"{value:,.1f}"
    cx, cy = WIDTH * 0.8, HEIGHT * 0.17
    settle = min(1.0, max(0.0, (t - 2.1) / 0.3))  # a small pop as the count lands
    pop = 1.0 + 0.12 * (1.0 - settle) * (1.0 if t >= 2.1 else 0.0)
    label = el("text", counter.label, x=cx, y=cy - 52, font_size=32, font_family=FONT, font_weight="700",
               text_anchor="middle", fill="#d4cfff", stroke="#262552", stroke_width=7, stroke_linejoin="round",
               paint_order="stroke", letter_spacing=1)
    number = el("text", shown, x=cx, y=cy + 28, font_size=84, font_family=FONT, font_weight="800",
                text_anchor="middle", fill="#ffd23f", stroke="#8a4a12", stroke_width=12, stroke_linejoin="round",
                paint_order="stroke")
    return group(label + number, transform=f"translate({cx:.1f} {cy:.1f}) scale({pop:.3f}) translate({-cx:.1f} {-cy:.1f})")


def build_svg(spec: SceneSpec, seed: int = 7, motion_phase: float = 0.0) -> str:
    cv = Canvas(WIDTH, HEIGHT)
    ground = HEIGHT * (FLOOR + 0.15)
    body = draw_background(cv, spec.setting, spec.time_of_day, seed)
    body += draw_ambient(spec.setting, spec.time_of_day, motion_phase * 4.0, WIDTH, HEIGHT, seed)

    # Back-to-front: smaller (farther) characters first.
    for index, ch in enumerate(sorted(spec.characters, key=lambda c: c.scale)):
        shadow = el("ellipse", cx=ch.x * WIDTH, cy=ground, rx=70 * ch.scale, ry=12 * ch.scale,
                    fill="#000", opacity=0.28)
        d = draw_character(cv, ch, WIDTH, HEIGHT, ground, motion_phase + index * 0.19)
        body += shadow + d.body

    body += rect(0, 0, WIDTH, HEIGHT, cv.radial(
        [(0.55, "#000", 0), (1, "#000", 0.5)], 0.5, 0.5, 0.75))
    if spec.time_of_day == "night":
        body += rect(0, 0, WIDTH, HEIGHT, "#050a1c", opacity=0.18)
    body += _caption(spec.caption, spec.highlight)
    return cv.document(body)


def rasterize(svg: str, out: Path) -> None:
    exe = shutil.which("rsvg-convert")
    if not exe:
        raise RenderError("rsvg-convert not found. Install librsvg2-bin.")
    out.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [exe, "-w", str(WIDTH), "-h", str(HEIGHT), "-f", "png", "-o", str(out)],
        input=svg.encode(), capture_output=True,
    )
    if result.returncode != 0:
        raise RenderError(result.stderr.decode(errors="replace").strip() or "rsvg-convert failed")


def render_scene(
    spec: SceneSpec, out: Path, seed: int = 7, motion_phase: float = 0.0
) -> Path:
    rasterize(build_svg(spec, seed, motion_phase), out)
    return out
