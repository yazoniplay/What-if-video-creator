"""Scene spec: the JSON contract between the script stage and the renderer.

Every field has a safe default, and unknown values fall back instead of
failing, so a slightly-off model output still renders a usable frame.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from whatif.render.svg import BLACK, is_hex

POSES = ("stand", "wave", "hands_on_head", "arms_out", "hold", "point")
EXPRESSIONS = ("neutral", "happy", "surprised", "worried")
HAIR = ("none", "short", "bun", "long", "cap")
HOLDING = (None, "baby", "clipboard", "book")
SETTINGS = (
    "hospital", "street", "classroom", "desert", "home", "office", "forest", "space",
)
MAX_CHARACTERS = 6


class SpecError(ValueError):
    pass


def _pick(value: Any, allowed: tuple, default: Any) -> Any:
    return value if value in allowed else default


def _color(value: Any, default: str) -> str:
    return value if is_hex(value) else default


def _number(value: Any, default: float, low: float, high: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return min(high, max(low, number))


@dataclass(frozen=True)
class CharacterSpec:
    x: float = 0.5
    scale: float = 1.0
    facing: str = "right"
    pose: str = "stand"
    expression: str = "neutral"
    outfit: str = "#6b7280"
    pants: str = "#243c43"
    shoes: str = "#e8e8e6"
    skin: str = BLACK
    hair: str = "none"
    hair_color: str = BLACK
    accessory: str | None = None
    holding: str | None = None
    label: str | None = None
    name: str | None = None  # stable identity across beats; used to match speakers

    @classmethod
    def from_dict(cls, raw: dict) -> "CharacterSpec":
        d = cls()
        label = raw.get("label")
        return cls(
            x=_number(raw.get("x"), d.x, 0.05, 0.95),
            scale=_number(raw.get("scale"), d.scale, 0.5, 1.3),
            facing=_pick(raw.get("facing"), ("left", "right"), d.facing),
            pose=_pick(raw.get("pose"), POSES, d.pose),
            expression=_pick(raw.get("expression"), EXPRESSIONS, d.expression),
            outfit=_color(raw.get("outfit"), d.outfit),
            pants=_color(raw.get("pants"), d.pants),
            shoes=_color(raw.get("shoes"), d.shoes),
            skin=_color(raw.get("skin"), d.skin),
            hair=_pick(raw.get("hair"), HAIR, d.hair),
            hair_color=_color(raw.get("hair_color"), d.hair_color),
            accessory="glasses" if raw.get("accessory") == "glasses" else None,
            holding=_pick(raw.get("holding"), HOLDING, None),
            label=label.strip().upper()[:18] if isinstance(label, str) and label.strip() else None,
            name=str(raw["name"]).strip().upper() if isinstance(raw.get("name"), str) and raw["name"].strip() else None,
        )


@dataclass(frozen=True)
class CounterSpec:
    """An on-screen stat that counts up, e.g. WORDS LEARNED 0 -> 259."""

    label: str
    start: float
    end: float

    @classmethod
    def from_dict(cls, raw: Any) -> "CounterSpec | None":
        if not isinstance(raw, dict) or not isinstance(raw.get("label"), str) or not raw["label"].strip():
            return None
        try:
            start, end = float(raw.get("from", 0)), float(raw["to"])
        except (KeyError, TypeError, ValueError):
            return None
        if not (abs(start) < 1e12 and abs(end) < 1e12) or start != start or end != end:
            return None
        return cls(raw["label"].strip().upper()[:24], start, end)


@dataclass(frozen=True)
class SceneSpec:
    setting: str = "street"
    time_of_day: str = "day"  # day | night | dusk
    characters: tuple[CharacterSpec, ...] = field(default_factory=tuple)
    caption: str = ""
    highlight: str = ""
    counter: CounterSpec | None = None

    @classmethod
    def from_dict(cls, raw: dict) -> "SceneSpec":
        if not isinstance(raw, dict):
            raise SpecError("scene spec must be a JSON object")
        chars = raw.get("characters") or []
        if not isinstance(chars, list):
            raise SpecError("'characters' must be a list")
        return cls(
            setting=_pick(raw.get("setting"), SETTINGS, "street"),
            time_of_day=_pick(raw.get("time_of_day"), ("day", "night", "dusk"), "day"),
            characters=tuple(
                CharacterSpec.from_dict(c) for c in chars[:MAX_CHARACTERS] if isinstance(c, dict)
            ),
            caption=str(raw.get("caption") or "").strip(),
            highlight=str(raw.get("highlight") or "").strip(),
            counter=CounterSpec.from_dict(raw.get("counter")),
        )
