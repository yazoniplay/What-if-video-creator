"""Command-line entry point: `whatif`."""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

from whatif import llm, script
from whatif.config import ConfigError, load_settings

USAGE = 'Usage: whatif check | whatif script "<topic>" [--minutes N] [--out FILE]'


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
        minutes_value, args = _take_option(args, "--minutes")
        minutes = float(minutes_value) if minutes_value else 8.0
    except ValueError as error:
        print(f"{error}\n{USAGE}", file=sys.stderr)
        return 2
    out = Path(out_value or "output/script.json")
    partial = out.with_name(out.stem + ".partial.json")

    def save_partial(progress: script.Script) -> None:
        partial.parent.mkdir(parents=True, exist_ok=True)
        partial.write_text(
            json.dumps(dataclasses.asdict(progress), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    topic = " ".join(args).strip()
    if not topic:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        settings = load_settings()
        result = script.generate_script(
            settings,
            topic,
            minutes,
            log=lambda m: print(m, file=sys.stderr, flush=True),
            checkpoint=save_partial,
        )
    except (ConfigError, llm.LLMError, script.ScriptError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    partial.unlink(missing_ok=True)
    out.write_text(
        json.dumps(dataclasses.asdict(result), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        f"Wrote {len(result.beats)} beats, {result.word_count} words "
        f"(~{result.estimated_minutes:.1f} min at {script.WORDS_PER_MINUTE} wpm) to {out}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args == ["check"]:
        return _check()
    if args and args[0] == "script":
        return _script(args[1:])
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
