"""Build an animated MP4 from generated beats and Cartesia narration.

Each beat gets its own illustrated scene, animated frame by frame (characters
walk in, blink, gesture and talk; the background moves; the camera pushes in;
captions follow the spoken words), then the clips are crossfaded and muxed
with the mixed-voice WAV.
"""
from __future__ import annotations

import dataclasses
import json
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

from whatif.render import animate, compose, scenery, sfx as sound, timeline
from whatif.render.spec import ChapterSpec, CharacterSpec, PropSpec, SceneSpec

FPS = 24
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
    guessed = scenery.guess_expression(value)
    if guessed:
        return guessed
    if any(word in value for word in ("worried", "fear", "risk", "uncertain", "danger", "anxious")):
        return "worried"
    if any(word in value for word in ("surprise", "shocked", "suddenly", "unexpected")):
        return "surprised"
    if any(word in value for word in ("smile", "relief", "happy", "celebrate")):
        return "happy"
    return "neutral"


def _pose(text: str) -> str:
    value = text.lower()
    action = scenery.guess_pose(value)
    if action:
        return action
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
    if re.search(r"\b(newborn|infant|baby|birth|born)\b", combined_text.lower()):
        holding = "baby"
    elif any(word in combined_text.lower() for word in ("clipboard", "medical record", "document", "form")):
        holding = "clipboard"
    elif any(word in combined_text.lower() for word in ("book", "study", "research")):
        holding = "book"
    else:
        holding = scenery.guess_holding(combined_text)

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
            # Stable identity: speaker IDs map straight to the voice that plays.
            "name": identity if identity.startswith(("girl_", "boy_")) else label,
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
    setting = scenery.guess_setting(setting_description) or scenery.guess_setting(combined) or "street"
    return SceneSpec(
        setting=setting,
        props=tuple(p for p in (PropSpec.from_dict(r) for r in scenery.guess_props(combined, setting, beat_index)) if p),
        weather=scenery.guess_weather(combined),
        extras=scenery.guess_extras(combined, setting, beat_index),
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


def _load_scenes(beats: list[dict], directed: Path | None) -> tuple[list[SceneSpec], dict[str, str]]:
    """Scene specs per beat, plus the speaker-ID -> character-name map for lip movement."""
    if directed is None:
        return [scene_for_beat(beat, i) for i, beat in enumerate(beats)], {}
    try:
        data = json.loads(directed.read_text(encoding="utf-8"))
        rows = data["scenes"]
        if not isinstance(rows, list) or len(rows) != len(beats):
            raise VideoError(f"Directed scenes ({len(rows)}) do not match the script's {len(beats)} beats")
        names = {c["voice"]: c["name"] for c in data.get("cast", []) if c.get("voice")}
        return [SceneSpec.from_dict(row) for row in rows], names
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as error:
        raise VideoError(f"Could not read directed scenes: {error}") from error


def _load_segments(timings: Path | None) -> list[dict] | None:
    if timings is None:
        return None
    try:
        segments = json.loads(timings.read_text(encoding="utf-8"))["segments"]
    except (OSError, json.JSONDecodeError, KeyError) as error:
        raise VideoError(f"Could not read timings file {timings}: {error}") from error
    if not segments or any("start" not in s or "duration" not in s for s in segments):
        raise VideoError("Timings file has no segment start/duration; regenerate it with `whatif voice`")
    return segments


def render_video(
    script_path: Path,
    audio_path: Path,
    out_path: Path,
    log=None,
    directed: Path | None = None,
    timings: Path | None = None,
    fps: int = FPS,
    workers: int | None = None,
    sfx: bool = True,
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
    scenes, speaker_names = _load_scenes(beats, directed)
    chapters = 0
    for at, beat in enumerate(beats):  # chapter cards for chapters after the first
        heading = beat.get("chapter") if isinstance(beat, dict) else None
        if isinstance(heading, str) and heading.strip():
            chapters += 1
            if chapters > 1 and not scenes[at].chapter and not scenes[at].title:
                scenes[at] = dataclasses.replace(scenes[at], chapter=ChapterSpec(chapters, heading.strip()[:80]))
    title = data.get("title")
    if isinstance(title, str) and title.strip() and not any(sc.title for sc in scenes):
        at = min(1, len(scenes) - 1)  # right after the intro beat
        scenes[at] = dataclasses.replace(scenes[at], title=title.strip()[:90])
    if timings is None and audio_path.with_suffix(".timestamps.json").exists():
        timings = audio_path.with_suffix(".timestamps.json")
    segments = _load_segments(timings)
    say(f"Timing: {'Cartesia word timestamps' if segments else 'estimated from word counts (no timings file)'}; "
        f"scenes: {'art-directed' if directed else 'keyword rules'}")
    try:
        plans = timeline.build_plans(beats, scenes, segments, duration, speaker_names)
    except (ValueError, KeyError) as error:
        raise VideoError(f"Could not build the beat timeline: {error}") from error
    beat_durations = [plan.duration for plan in plans]
    beat_durations[-1] += max(0.0, duration - sum(beat_durations))  # absorb any trailing audio
    out_path.parent.mkdir(parents=True, exist_ok=True)
    transition = min(0.18, min(beat_durations[:-1], default=0.18) * 0.25)
    say(f"Animating {len(beats)} scenes at {fps} FPS ({duration:.1f}s, {transition:.2f}s crossfades)")

    with tempfile.TemporaryDirectory(prefix="whatif-video-", dir=str(out_path.parent)) as tmp:
        work = Path(tmp)
        clips: list[Path] = []
        for beat_index, (plan, beat_duration) in enumerate(zip(plans, beat_durations), start=1):
            say(f"Animating scene {beat_index}/{len(beats)}: {plan.scene.setting}")
            clip_path = work / f"scene_{beat_index:03d}.mp4"
            clip_duration = beat_duration + (transition if beat_index < len(beats) else 0)
            try:
                animate.render_clip(plan, clip_path, clip_duration, fps, ffmpeg, workers, seed=beat_index)
            except compose.RenderError as error:
                raise VideoError(f"Could not animate scene {beat_index}: {error}") from error
            clips.append(clip_path)

        # Each scene is extended by one transition duration (except the last).
        # The xfade overlap then lands exactly on the estimated beat boundaries
        # and keeps the final video duration equal to the narration WAV.
        command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        for clip in clips:
            command.extend(["-i", str(clip)])
        command.extend(["-i", str(audio_path)])
        audio_map = f"{len(clips)}:a:0"
        if sfx:
            cues = sound.events_for(plans)
            effects = sound.render_track(cues, duration, work / "sfx.wav")
            command.extend(["-i", str(effects)])
            say(f"Sound effects: {len(cues)} cues mixed under the narration")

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

        if sfx:  # narration at full volume, effects quietly underneath
            filters.append(f"[{len(clips)}:a][{len(clips) + 1}:a]amix=inputs=2:weights='1 0.45':normalize=0:duration=first[aout]")
            audio_map = "[aout]"
        command.extend([
            "-filter_complex", ";".join(filters),
            "-map", f"[{current}]",
            "-map", audio_map,
            "-t", f"{duration:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-r", str(fps), "-pix_fmt", "yuv420p",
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
