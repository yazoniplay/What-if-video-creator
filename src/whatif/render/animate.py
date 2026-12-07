"""Render one beat as a real animated clip.

Per beat: the static background is rasterized once and cached. Every frame
then draws only what moves (ambient details, characters) as a
transparent SVG layer, composites it over the background, applies a slow
camera move, and overlays the caption chunk for that moment. Frames are piped
straight into FFmpeg.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import tempfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageFilter

from whatif.render import anim, bubbles, extras, hud
from whatif.render import shots as shotlib
from whatif.render.backgrounds import FLOOR, OUTDOOR, draw_ambient, draw_background, draw_dust, draw_weather, window_light
from whatif.render.characters import draw_character
from whatif.render.compose import HEIGHT, WIDTH, RenderError, _caption, counter_svg
from whatif.render.props import draw_prop
from whatif.render.spec import CharacterSpec
from whatif.render.svg import Canvas, el, group, rect
from whatif.render.timeline import BeatPlan

CAPTION_POP = 0.12  # seconds for a caption to fade in
BG_BLUR = 4.5      # background softness; characters stay sharp, as in the reference look


def _rsvg(svg: str) -> Image.Image:
    exe = shutil.which("rsvg-convert")
    if not exe:
        raise RenderError("rsvg-convert not found. Install librsvg2-bin.")
    result = subprocess.run([exe, "-w", str(WIDTH), "-h", str(HEIGHT), "-f", "png"],
                            input=svg.encode(), capture_output=True)
    if result.returncode != 0:
        raise RenderError(result.stderr.decode(errors="replace").strip() or "rsvg-convert failed")
    return Image.open(io.BytesIO(result.stdout)).convert("RGBA")


@lru_cache(maxsize=24)
def static_background(setting: str, tod: str, seed: int) -> Image.Image:
    cv = Canvas(WIDTH, HEIGHT)
    body = draw_background(cv, setting, tod, seed)
    soft = _rsvg(cv.document(body)).filter(ImageFilter.GaussianBlur(BG_BLUR))
    cv = Canvas(WIDTH, HEIGHT)  # glow, vignette and night tint go on top of the blurred scene
    glow = rect(0, 0, WIDTH, HEIGHT, cv.radial([(0, "#fff2d0", 0.2), (1, "#fff2d0", 0)], 0.5, 0.3, 0.55))
    glow += window_light(cv, setting, tod, WIDTH, HEIGHT)
    glow += rect(0, 0, WIDTH, HEIGHT, cv.radial([(0.5, "#000", 0), (1, "#000", 0.55)], 0.5, 0.5, 0.75))
    if tod == "night":
        glow += rect(0, 0, WIDTH, HEIGHT, "#050a1c", opacity=0.18)
    soft.alpha_composite(_rsvg(cv.document(glow)))
    return soft


@lru_cache(maxsize=256)
def caption_layer(text: str, highlight: str) -> Image.Image:
    return _rsvg(Canvas(WIDTH, HEIGHT).document(_caption(text, highlight)))


def _seed_for(ch: CharacterSpec, index: int) -> int:
    return zlib.crc32((ch.name or ch.label or str(index)).encode()) % 1000


class BeatAnimator:
    def __init__(self, plan: BeatPlan, seed: int = 7) -> None:
        self.plan = plan
        self.seed = seed
        self.scene = plan.scene
        self.extras = extras.make_extras(self.scene, seed)
        spoken = plan.announce + 0.5 if plan.announce else None  # card stays up while it is read, plus a beat
        self.title_length = min(spoken or hud.TITLE_LENGTH, max(1.0, plan.duration - 0.2))
        self.chapter_length = min(spoken or hud.CHAPTER_LENGTH, max(1.0, plan.duration - 0.2))
        self.order = sorted(range(len(self.scene.characters)), key=lambda i: self.scene.characters[i].scale)
        self.entrances = {}
        for i, ch in enumerate(self.scene.characters):
            if not ch.name or ch.name not in plan.present_before:
                self.entrances[i] = anim.entrance_for(ch.x, WIDTH)
        xs = [c.x for c in self.scene.characters]
        self.focus = sum(xs) / len(xs) if xs else 0.5
        self.background = static_background(self.scene.setting, self.scene.time_of_day, seed).convert("RGB")

    def _box(self, t: float) -> tuple[float, float, float, float]:
        shot = shotlib.shot_at(self.plan.shots, t)
        ref_h = min(HEIGHT, WIDTH * 0.8)
        target, char_h = None, ref_h * 0.44
        if shot.target is not None and shot.target < len(self.scene.characters):
            ch = self.scene.characters[shot.target]
            char_h = ref_h * 0.44 * ch.scale
            target = (ch.x * WIDTH, HEIGHT * (FLOOR + 0.15))
        elif self.scene.characters:
            target = (self.focus * WIDTH, HEIGHT * (FLOOR + 0.15))
        return anim.shot_box(shot.framing, t - shot.start, shot.end - shot.start,
                             self.plan.shots.index(shot), target, char_h, WIDTH, HEIGHT)

    def _dynamic(self, t: float, box: tuple[float, float, float, float]) -> Image.Image:
        """Moving layer in screen space: the world is drawn through the camera
        transform (so close-ups stay sharp vector art); dust and counters
        are drawn on screen afterwards."""
        cv = Canvas(WIDTH, HEIGHT)
        left, top, right, _ = box
        zoom = WIDTH / (right - left)
        ground = HEIGHT * (FLOOR + 0.15)
        ambient = draw_ambient(self.scene.setting, self.scene.time_of_day, t, WIDTH, HEIGHT, self.seed)
        world = group(ambient, filter=cv.blur(BG_BLUR * 0.6)) if ambient else ""
        for prop in self.scene.props:
            if prop.layer == "back":
                world += draw_prop(prop.name, prop.x * WIDTH, ground, prop.scale, t)
        back_ground = ground * extras.BACK_GROUND
        for person in self.extras:  # further back than the cast, drawn first
            state = person.state(t, WIDTH)
            sp = person.spec
            world += el("ellipse", cx=sp.x * WIDTH + state.dx, cy=back_ground, rx=70 * sp.scale,
                        ry=12 * sp.scale, fill="#000", opacity=0.2)
            world += person.chair(back_ground, WIDTH, t)
            world += draw_character(cv, sp, WIDTH, HEIGHT, back_ground, anim=state).body
            world += person.desk(back_ground, WIDTH, t)
        said: list[tuple[str, tuple[float, float, float], float]] = []
        for i in self.order:
            ch = self.scene.characters[i]
            state = anim.character_anim(
                pose=ch.pose, scale=ch.scale, x_fraction=ch.x, width=WIDTH, t=t,
                entrance=self.entrances.get(i), talking=self.plan.speaking(ch.name, t),
                seed=_seed_for(ch, i), seated=ch.seated)
            world += el("ellipse", cx=ch.x * WIDTH + state.dx, cy=ground, rx=70 * ch.scale,
                        ry=12 * ch.scale, fill="#000", opacity=0.28)
            if ch.seated:
                world += draw_prop("chair", ch.x * WIDTH + state.dx, ground, ch.scale * 1.6, t)
            drawn = draw_character(cv, ch, WIDTH, HEIGHT, ground, anim=state)
            world += drawn.body
            talk = self.plan.talk_at(ch.name, t)
            if talk and talk.text:
                said.append((talk.text, (drawn.head_x, drawn.head_y, drawn.head_r), t - talk.start))
            wanted = bubbles.bubble_for(ch.pose, state.expression or ch.expression)
            if wanted and not talk and shotlib.shot_at(self.plan.shots, t).framing != shotlib.CLOSEUP:
                world += bubbles.bubble_svg(*wanted, drawn.head_x, drawn.head_y, drawn.head_r, t, ch.facing == "right")
        for prop in self.scene.props:
            if prop.layer == "front":
                world += draw_prop(prop.name, prop.x * WIDTH, ground, prop.scale, t)
        camera = f"scale({zoom:.5f}) translate({-left:.2f} {-top:.2f})"
        front = draw_dust(t, WIDTH, HEIGHT, self.seed)
        for text, (hx, hy, hr), age in said:  # spoken lines, in screen space so they stay readable at any zoom
            front += bubbles.say_svg(text, ((hx - left) * zoom, (hy - top) * zoom, hr * zoom), age, WIDTH, HEIGHT)
        if self.scene.weather and self.scene.setting in OUTDOOR:
            front += draw_weather(self.scene.weather, t, WIDTH, HEIGHT, self.seed)
        if self.scene.counter:
            front += counter_svg(self.scene.counter, t)
        if self.scene.tracker:
            front += hud.tracker_svg(self.scene.tracker, t, self.plan.duration)
        if self.scene.overlay and not self.scene.title and not self.scene.chapter:
            front += hud.overlay_svg(self.scene.overlay, t, self.plan.duration)
        if self.scene.hotbar:
            front += hud.hotbar_svg(self.scene.hotbar, t)
        if self.scene.title:
            front += hud.title_svg(self.scene.title, t, self.title_length)
        elif self.scene.chapter:
            front += hud.chapter_svg(self.scene.chapter.number, self.scene.chapter.heading, t, self.chapter_length)
        return _rsvg(cv.document(group(world, transform=camera) + front))

    def frame(self, t: float) -> bytes:
        box = self._box(t)
        view = self.background.resize((WIDTH, HEIGHT), Image.BILINEAR, box=box).convert("RGBA")
        view.alpha_composite(self._dynamic(t, box))
        view = view.convert("RGB")
        caption = self.plan.caption_at(t)
        if caption and not (self.scene.title and t < self.title_length):  # the title card owns the screen
            layer = caption_layer(caption.text, caption.highlight)
            fade = anim.clamp((t - caption.start) / CAPTION_POP)
            if fade < 1.0:
                layer = layer.copy()
                layer.putalpha(layer.getchannel("A").point(lambda v: int(v * fade)))
            view.paste(layer, (0, 0), layer)
        return view.tobytes()


def render_clip(plan: BeatPlan, out_path: Path, duration: float, fps: int,
                ffmpeg: str, workers: int | None = None, seed: int = 7) -> None:
    """Encode `duration` seconds of the beat (which may run past its end for a crossfade)."""
    frames = max(1, round(duration * fps))
    animator = BeatAnimator(plan, seed)
    workers = workers or min(4, os.cpu_count() or 1)
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{WIDTH}x{HEIGHT}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
               "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(out_path)]
    with tempfile.TemporaryFile() as errors, ThreadPoolExecutor(max_workers=workers) as pool:
        proc = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=errors)
        try:
            batch = workers * 3
            for first in range(0, frames, batch):
                indices = range(first, min(frames, first + batch))
                for data in pool.map(lambda n: animator.frame(n / fps), indices):
                    proc.stdin.write(data)
            proc.stdin.close()
        except BrokenPipeError:
            pass
        finally:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
            code = proc.wait()
        if code:
            errors.seek(0)
            raise RenderError(f"FFmpeg failed encoding a beat clip: {errors.read().decode(errors='replace')[-1500:]}")
