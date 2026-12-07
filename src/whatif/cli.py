"""Command-line entry point: `whatif`."""

from __future__ import annotations

import dataclasses
import json
import math
import sys
from pathlib import Path

from whatif import llm, research, script
from whatif.config import ConfigError, load_settings

USAGE = (
    'Usage: whatif check | whatif script "<topic>" [--minutes N | --short [--seconds N]] [--out FILE] '
    '| whatif voice SCRIPT.json [--out FILE] | whatif scene SCENE.json [--out FILE] '
    '| whatif scenes SCRIPT.json [--timings FILE] [--directed FILE] [--out-dir DIR] '
    '| whatif direct SCRIPT.json [--out FILE] '
    '| whatif video SCRIPT.json AUDIO.wav [--out FILE] [--directed FILE] [--timings FILE] [--fps N] [--no-sfx] [--vertical]'
    '| whatif scene|scenes ... [--vertical]'
)


def _check() -> int:
    try:
        load_settings()
    except ConfigError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1
    print("Configuration OK. No API calls were made.")
    return 0


def _take_option(args: list[str], name: str) -> tuple[str | None, list[str]]:
    if name not in args:
        return None, args
    index = args.index(name)
    if index + 1 >= len(args):
        raise ValueError(f"{name} needs a value")
    return args[index + 1], args[:index] + args[index + 2 :]


def _script(args: list[str]) -> int:
    try:
        out_value, args = _take_option(args, "--out")
        seconds_value, args = _take_option(args, "--seconds")
        short = "--short" in args
        args = [a for a in args if a != "--short"]
        minutes_value, args = _take_option(args, "--minutes")
        minutes = float(minutes_value) if minutes_value else 8.0
        if not math.isfinite(minutes):
            raise ValueError("--minutes must be a finite number")
    except ValueError as error:
        print(f"{error}\n{USAGE}", file=sys.stderr)
        return 2
    out = Path(out_value or "output/script.json")
    partial = out.with_name(out.stem + ".partial.json")

    def save_partial(progress: script.Script) -> None:
        partial.parent.mkdir(parents=True, exist_ok=True)
        partial.write_text(json.dumps(dataclasses.asdict(progress), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    topic = " ".join(args).strip()
    if not topic:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        settings = load_settings()
        log = lambda m: print(m, file=sys.stderr, flush=True)  # noqa: E731
        if short:
            result = script.generate_short(settings, topic, float(seconds_value) if seconds_value else 45.0, log=log)
        else:
            result = script.generate_script(settings, topic, minutes, log=log, checkpoint=save_partial)
    except (ConfigError, llm.LLMError, script.ScriptError, research.ResearchError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    partial.unlink(missing_ok=True)
    out.write_text(json.dumps(dataclasses.asdict(result), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    length = f"~{result.word_count / script.SHORT_WORDS_PER_SECOND:.0f} s short" if short else f"~{result.estimated_minutes:.1f} min at {script.WORDS_PER_MINUTE} wpm"
    print(f"Wrote {len(result.beats)} beats, {result.word_count} words ({length}) to {out}")
    return 0


def _voice(args: list[str]) -> int:
    from whatif import voice

    try:
        out_value, args = _take_option(args, "--out")
    except ValueError as error:
        print(f"{error}\n{USAGE}", file=sys.stderr)
        return 2
    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        settings = load_settings()
        voice.generate_voice(settings, Path(args[0]), Path(out_value or "output/narration.wav"), log=lambda m: print(m, file=sys.stderr, flush=True))
    except (ConfigError, voice.VoiceError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Cartesia narration ready: {out_value or 'output/narration.wav'}")
    return 0


def _scene(args: list[str]) -> int:
    from whatif.render import compose, spec

    try:
        out_value, args = _take_option(args, "--out")
    except ValueError as error:
        print(f"{error}\n{USAGE}", file=sys.stderr)
        return 2
    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    out = Path(out_value or "output/scene.png")
    try:
        raw = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        compose.render_scene(spec.SceneSpec.from_dict(raw), out)
    except (OSError, json.JSONDecodeError, spec.SpecError, compose.RenderError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Scene written to {out}")
    return 0


def _video(args: list[str]) -> int:
    from whatif.render import video

    sfx = "--no-sfx" not in args
    args = [a for a in args if a != "--no-sfx"]
    try:
        out_value, args = _take_option(args, "--out")
        directed_value, args = _take_option(args, "--directed")
        timings_value, args = _take_option(args, "--timings")
        fps_value, args = _take_option(args, "--fps")
        fps = int(fps_value) if fps_value else video.FPS
        if not 1 <= fps <= 60:
            raise ValueError("--fps must be between 1 and 60")
    except ValueError as error:
        print(f"{error}\n{USAGE}", file=sys.stderr)
        return 2
    if len(args) != 2:
        print(USAGE, file=sys.stderr)
        return 2
    out = Path(out_value or "output/final.mp4")
    try:
        video.render_video(
            Path(args[0]), Path(args[1]), out,
            log=lambda message: print(message, file=sys.stderr, flush=True),
            directed=Path(directed_value) if directed_value else None,
            timings=Path(timings_value) if timings_value else None,
            fps=fps,
            sfx=sfx,
        )
    except (OSError, video.VideoError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Video ready: {out}")
    return 0


def _direct(args: list[str]) -> int:
    from whatif import direct

    try:
        out_value, args = _take_option(args, "--out")
    except ValueError as error:
        print(f"{error}\n{USAGE}", file=sys.stderr)
        return 2
    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    out = Path(out_value or "output/scenes.json")
    try:
        script_data = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        directed = direct.direct_scenes(load_settings(), script_data, log=lambda m: print(m, file=sys.stderr, flush=True))
    except (OSError, ValueError, ConfigError, llm.LLMError, script.ScriptError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(directed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Directed {len(directed['scenes'])} scenes ({len(directed['cast'])} characters) to {out}")
    return 0


def _beat_times(timings_path: Path, beat_count: int) -> dict[int, tuple[float, float]]:
    """Map beat number -> (start, end) seconds from narration.timestamps.json."""
    data = json.loads(timings_path.read_text(encoding="utf-8"))
    spans: dict[int, tuple[float, float]] = {}
    for seg in data.get("segments", []):
        if "start" not in seg or "duration" not in seg:
            raise ValueError("Timings file has no start/duration; regenerate it with `whatif voice`")
        begin, end = seg["start"], seg["start"] + seg["duration"]
        old = spans.get(seg["beat"])
        spans[seg["beat"]] = (min(old[0], begin), max(old[1], end)) if old else (begin, end)
    missing = [n for n in range(1, beat_count + 1) if n not in spans]
    if missing:
        raise ValueError(f"Timings file has no audio for beats {missing[:5]}")
    return spans


def _scenes(args: list[str]) -> int:
    from whatif import direct
    from whatif.render import compose, spec

    try:
        out_value, args = _take_option(args, "--out-dir")
        timings_value, args = _take_option(args, "--timings")
        directed_value, args = _take_option(args, "--directed")
    except ValueError as error:
        print(f"{error}\n{USAGE}", file=sys.stderr)
        return 2
    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    out_dir = Path(out_value or "output/frames")
    try:
        script_data = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        if directed_value:
            directed = json.loads(Path(directed_value).read_text(encoding="utf-8"))
        else:
            directed = direct.direct_scenes(load_settings(), script_data, log=lambda m: print(m, file=sys.stderr, flush=True))
        scenes = directed["scenes"]
        if len(scenes) != len(script_data["beats"]):
            raise ValueError("Directed scenes do not match the script's beats")
        times = _beat_times(Path(timings_value), len(scenes)) if timings_value else {}
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "scenes.json").write_text(json.dumps(directed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        timeline = []
        for number, raw in enumerate(scenes, start=1):
            frame = out_dir / f"beat_{number:03d}.png"
            compose.render_scene(spec.SceneSpec.from_dict(raw), frame)
            entry = {"beat": number, "frame": frame.name}
            if number in times:
                entry.update(start=round(times[number][0], 3), end=round(times[number][1], 3))
            timeline.append(entry)
        (out_dir / "timeline.json").write_text(json.dumps(timeline, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, ConfigError, llm.LLMError, script.ScriptError, compose.RenderError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Rendered {len(scenes)} frames to {out_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if "--vertical" in args:  # must be set before any whatif.render module is imported
        import os

        os.environ["WHATIF_VERTICAL"] = "1"
        args = [a for a in args if a != "--vertical"]
    if args == ["check"]:
        return _check()
    if args and args[0] == "script":
        return _script(args[1:])
    if args and args[0] == "voice":
        return _voice(args[1:])
    if args and args[0] == "direct":
        return _direct(args[1:])
    if args and args[0] == "scenes":
        return _scenes(args[1:])
    if args and args[0] == "scene":
        return _scene(args[1:])
    if args and args[0] == "video":
        return _video(args[1:])
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
