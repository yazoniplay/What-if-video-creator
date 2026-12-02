"""Command-line entry point: `whatif`."""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

from whatif import llm, script
from whatif.config import ConfigError, load_settings

USAGE = 'Usage: whatif check | whatif script "<topic>" [--out FILE]'


def _check() -> int:
    try:
        load_settings()
    except ConfigError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1
    print("Configuration OK. No API calls were made.")
    return 0


def _script(args: list[str]) -> int:
    out = Path("output/script.json")
    if "--out" in args:
        index = args.index("--out")
        if index + 1 >= len(args):
            print(USAGE, file=sys.stderr)
            return 2
        out = Path(args[index + 1])
        args = args[:index] + args[index + 2 :]
    topic = " ".join(args).strip()
    if not topic:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        settings = load_settings()
        result = script.generate_script(settings, topic)
    except (ConfigError, llm.LLMError, script.ScriptError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(dataclasses.asdict(result), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(result.beats)} beats to {out}")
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
