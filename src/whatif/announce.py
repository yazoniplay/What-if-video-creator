"""Which beats open with the title or a chapter heading, shared by the voice step
(which speaks them) and the video step (which shows them), so the two never disagree."""

from __future__ import annotations

from dataclasses import dataclass

_WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
          "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty")


@dataclass(frozen=True)
class Announcement:
    kind: str          # "title" or "chapter"
    text: str          # what the narrator says
    heading: str       # what the card shows
    number: int = 0    # chapter number, for chapter cards


def plan(beats: list, title: str | None) -> dict[int, Announcement]:
    """Announcements keyed by 0-based beat index.

    The title is spoken right after the intro (beat 2, or beat 1 in a one-beat
    script). Chapter 1 opens the video, so only chapters 2+ get a spoken card,
    and a chapter that starts on the title beat yields to the title.
    """
    found: dict[int, Announcement] = {}
    if not beats:
        return found
    title = " ".join((title or "").split())
    title_beat = min(1, len(beats) - 1)
    if title:
        found[title_beat] = Announcement("title", title, title)
    number = 0
    for index, beat in enumerate(beats):
        heading = beat.get("chapter") if isinstance(beat, dict) else None
        if not isinstance(heading, str) or not heading.strip():
            continue
        number += 1
        heading = " ".join(heading.split())
        if number > 1 and index not in found:
            word = _WORDS[number] if number < len(_WORDS) else str(number)
            found[index] = Announcement("chapter", f"Chapter {word}. {heading}", heading, number)
    return found


def plan_for(data: object) -> dict[int, Announcement]:
    """Announcements for a loaded script.json. Short videos open on the joke: no title or chapter cards."""
    if not isinstance(data, dict) or data.get("format") == "short":
        return {}
    return plan(data.get("beats") if isinstance(data.get("beats"), list) else [], data.get("title"))
