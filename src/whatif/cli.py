"""Command-line entry point: `whatif`."""

from __future__ import annotations

import sys

from whatif.config import ConfigError, load_settings


def _check() -> int:
    try:
        load_settings()
    except ConfigError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1
    print("Configuration OK. No API calls were made.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args == ["check"]:
        return _check()
    print("Usage: whatif check", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
