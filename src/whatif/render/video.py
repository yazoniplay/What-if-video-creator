"""Build an animated MP4 from generated beats and Cartesia narration.

Each beat gets its own illustrated scene. Four character-motion keyframes are
rendered per beat, then FFmpeg interpolates them and adds a continuous camera
push/pan before muxing the mixed-voice WAV.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

from whatif.render import compose
from whatif.render.spec import CharacterSpec, SceneSpec

FPS = 24
KEYFRAMES = 4
_PALETTE = ("#4e8c91", "#d18b55", "#667da8", "#8b729c", "#668b68")


class VideoError(RuntimeError):
    """Raised when an animated video cannot be assembled."""


def _setting(description: str) -> str | None:
    value = description.lower()
    rules = (
        (("hospital", "clinic", "ward", "delivery room", "medical", "doctor"), "hospital"),
        (("classroom", "school", "lecture", "university", "teacher"), "classroom"),
        (("home", "house", "living room", "kitchen", "family"), "home"),
        (("office", "court", "registry", "government", "lawyer", "legal", "records"), "office"),
        (("desert", "sand", "dune"), "desert"),
        (("forest", "woodland", "trees"), "forest"),
        (("space", "orbit", "planet", "rocket"), "space"),
        (("street", "city", "road", "outside", "sidewalk"), "street"),
    )
    for words, setting in rules:
        if any(word in value for word in words):
            return setting
    return None


def _time_of_day(description: str, beat_index: int) -> str:
    value = description.lower()
    if any(word in value for word in ("night", "midnight", "dark", "evening")):
        return "night"
    if any(word in value for word in ("sunset", "dusk", "dawn", "sunrise")):
        return "dusk"
    return ("day", "dusk", "day", "night")[beat_index % 4]


def _expression(text: str) -> str:
    value = text.lower()
    if any(word in value for word in ("worried", "fear", "risk", "uncertain", "danger", "anxious")):
        return "worried"
    if any(word in value for word in ("surprise", "shocked", "suddenly", "unexpected")):
        return "surprised"
    if any(word in value for word in ("smile", "relief", "happy", "celebrate")):
        return "happy"
    return "neutral"


def _pose(text: str) -> str:
    value = text.lower()
    if any(word in value for word in ("point", "show", "indicate", "explain")):
        return "point"
    if any(word in value for word in ("what?", "how?", "why?", "question")):
        return "arms_out"
    if any(word in value for word in ("wave", "hello", "welcome")):
        return "wave"
    if any(word in value for word in ("shock", "shocked", "panic", "surprise")):
        return "hands_on_head"
    return "stand"


def _characters(beat: dict[str, Any], combined_text: str) -> tuple[CharacterSpec, ...]:
    dialogue = beat.get("dialogue") or []
    speakers: list[str] = []
    for line in dialogue:
        if isinstance(line, dict):
            speaker = line.get("speaker")
            if isinstance(speaker, str) and speaker not in speakers:
                speakers.append(speaker)

    if speakers:
        identities = speakers[:3]
        labels = [speaker.replace("_", " ").upper() for speaker in identities]
    else:
        raw = beat.get("characters") or []
        labels = [item.strip()[:18].upper() for item in raw if isinstance(item, str) and item.strip()][:3]
        if not labels:
            labels = ["HOST"]
        identities = [f"character_{i}" for i in range(len(labels))]

    positions = {1: (0.5,), 2: (0.34, 0.68), 3: (0.22, 0.5, 0.78)}[len(labels)]
    pose = _pose(combined_text)
    expression = _expression(combined_text)
    holding = None
    if any(word in combined_text.lower() for word in ("newborn", "infant", "baby", "birth")):
        holding = "baby"
    elif any(word in combined_text.lower() for word in ("clipboard", "medical record", "document", "form")):
        holding = "clipboard"
    elif any(word in combined_text.lower() for word in ("book", "study", "research")):
        holding = "book"

    result = []
    for index, (identity, label, x) in enumerate(zip(identities, labels, positions)):
        girl = identity.startswith("girl_")
        stable_color_index = (
            int(identity.rsplit("_", 1)[1]) - 1
            if identity.startswith(("girl_", "boy_")) else index
        )
        result.append(CharacterSpec.from_dict({
            "x": x,
            "scale": 0.94 if len(labels) > 1 else 1.0,
            "facing": "right" if index == 0 else "left",
            "pose": pose if index == 0 else "stand",
            "expression": expression if index == 0 else "neutral",
            "outfit": _PALETTE[stable_color_index % len(_PALETTE)],
            "pants": "#263642",
            "shoes": "#e9e7df",
            "hair": "long" if girl else "short",
            "hair_color": "#25252b",
            "holding": holding if index == 0 else None,
            "label": label,
        }))
    return tuple(result)


def scene_for_beat(beat: dict[str, Any], beat_index: int) -> SceneSpec:
    narration = str(beat.get("narration") or "").strip()
    dialogue = beat.get("dialogue") or []
    dialogue_text = " ".join(
        str(line.get("text", "")) for line in dialogue if isinstance(line, dict)
    )
    combined = f"{narration} {dialogue_text}"
    emphasis = beat.get("emphasis") or []
    highlight = emphasis[0] if emphasis and isinstance(emphasis[0], str) else ""
    setting_description = str(beat.get("setting") or "")
    setting = _setting(setting_description) or _setting(combined) or "street"
    return SceneSpec(
        setting=setting,
        time_of_day=_time_of_day(str(beat.get("setting") or ""), beat_index),
        characters=_characters(beat, combined),
        caption=narration,
        highlight=highlight,
    )


def _audio_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as wav:
            if wav.getframerate() <= 0:
                raise VideoError("Narration WAV has an invalid sample rate")
            duration = wav.getnframes() / wav.getframerate()
    except (OSError, wave.Error) as error:
        raise VideoError(f"Could not read narration WAV: {error}") from error
    if duration <= 0:
        raise VideoError("Narration WAV is empty")
    return duration


def _beat_durations(beats: list[dict[str, Any]], total: float) -> list[float]:
    weights = []
    for beat in beats:
        narration = str(beat.get("narration") or "")
        dialogue = beat.get("dialogue") or []
        spoken = len(narration.split()) + sum(
            len(str(line.get("text") or "").split())
            for line in dialogue if isinstance(line, dict)
        )
        weights.append(max(1, spoken))
    denominator = sum(weights)
    durations = [total * weight / denominator for weight in weights]
    # Avoid a rounding gap at the end of the video.
    durations[-1] += total - sum(durations)
    return durations


def _concat_quote(path: Path) -> str:
    return str(path.resolve()).replace("'", "'\\''")


def render_video(
    script_path: Path,
    audio_path: Path,
    out_path: Path,
    log=None,
) -> Path:
    say = log or (lambda _message: None)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise VideoError("ffmpeg not found. Install FFmpeg before rendering the MP4.")
    try:
        data = json.loads(script_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise VideoError(f"Could not read script JSON: {error}") from error
    beats = data.get("beats") if isinstance(data, dict) else None
    if not isinstance(beats, list) or not beats:
        raise VideoError("Script JSON must contain a non-empty beats array")
    for index, beat in enumerate(beats, start=1):
        if not isinstance(beat, dict) or not isinstance(beat.get("narration"), str):
            raise VideoError(f"Beat {index} is missing narration")

    duration = _audio_duration(audio_path)
    beat_durations = _beat_durations(beats, duration)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    transition = min(0.18, min(beat_durations[:-1], default=0.18) * 0.25)
    say(
        f"Building {len(beats)} animated scenes at {FPS} FPS "
        f"({duration:.1f}s, {transition:.2f}s crossfades)"
    )

    with tempfile.TemporaryDirectory(prefix="whatif-video-", dir=str(out_path.parent)) as tmp:
        work = Path(tmp)
        clips: list[Path] = []
        scene_filter = (
            f"minterpolate=fps={FPS}:mi_mode=blend,"
            "zoompan=z='1.02+0.025*(0.5+0.5*sin(on/180))':"
            "x='iw/2-(iw/zoom/2)+sin(on/70)*10':"
            "y='ih/2-(ih/zoom/2)+sin(on/95)*5':"
            f"d=1:s={compose.WIDTH}x{compose.HEIGHT}:fps={FPS},"
            "format=yuv420p"
        )

        for beat_index, (beat, beat_duration) in enumerate(
            zip(beats, beat_durations), start=1
        ):
            scene = scene_for_beat(beat, beat_index - 1)
            say(f"Animating scene {beat_index}/{len(beats)}: {scene.setting}")
            clip_duration = beat_duration + (transition if beat_index < len(beats) else 0)
            frame_duration = clip_duration / KEYFRAMES
            concat_path = work / f"scene_{beat_index:03d}.txt"
            entries: list[str] = []
            for frame_index in range(KEYFRAMES):
                phase = frame_index / KEYFRAMES
                frame_path = work / f"beat_{beat_index:03d}_{frame_index:02d}.png"
                try:
                    compose.render_scene(
                        scene, frame_path, seed=beat_index, motion_phase=phase
                    )
                except compose.RenderError as error:
                    raise VideoError(
                        f"Could not render scene {beat_index}, keyframe {frame_index + 1}: {error}"
                    ) from error
                entries.append(f"file '{_concat_quote(frame_path)}'\\n")
                entries.append(f"duration {frame_duration:.6f}\\n")
            last_frame = work / f"beat_{beat_index:03d}_{KEYFRAMES - 1:02d}.png"
            entries.append(f"file '{_concat_quote(last_frame)}'\\n")
            concat_path.write_text("".join(entries), encoding="utf-8")

            clip_path = work / f"scene_{beat_index:03d}.mp4"
            scene_command = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_path),
                "-vf", scene_filter, "-t", f"{clip_duration:.6f}",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-r", str(FPS), "-pix_fmt", "yuv420p", str(clip_path),
            ]
            rendered = subprocess.run(scene_command, capture_output=True, text=True)
            if rendered.returncode:
                detail = (rendered.stderr or "FFmpeg scene encoding failed").strip()
                raise VideoError(
                    f"Could not encode scene {beat_index}: {detail[-1800:]}"
                )
            clips.append(clip_path)

        # Each scene is extended by one transition duration (except the last).
        # The xfade overlap then lands exactly on the estimated beat boundaries
        # and keeps the final video duration equal to the narration WAV.
        command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        for clip in clips:
            command.extend(["-i", str(clip)])
        command.extend(["-i", str(audio_path)])

        filters: list[str] = []
        for index in range(len(clips)):
            filters.append(
                f"[{index}:v]settb=AVTB,setpts=PTS-STARTPTS,format=yuv420p[v{index}]"
            )
        current = "v0"
        elapsed = 0.0
        for index in range(1, len(clips)):
            elapsed += beat_durations[index - 1]
            next_label = f"x{index}"
            filters.append(
                f"[{current}][v{index}]xfade=transition=fade:"
                f"duration={transition:.6f}:offset={elapsed:.6f}[{next_label}]"
            )
            current = next_label

        command.extend([
            "-filter_complex", ";".join(filters),
            "-map", f"[{current}]",
            "-map", f"{len(clips)}:a:0",
            "-t", f"{duration:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-r", str(FPS), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            str(out_path),
        ])
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            detail = (result.stderr or "FFmpeg final assembly failed").strip()
            raise VideoError(detail[-2500:])

    if not out_path.exists() or out_path.stat().st_size == 0:
        raise VideoError("FFmpeg completed but did not create a video file")
    say(f"Animated MP4 ready: {out_path} ({out_path.stat().st_size:,} bytes)")
    return out_path
