"""Scene spec: the JSON contract between the script stage and the renderer.

Every field has a safe default, and unknown values fall back instead of
failing, so a slightly-off model output still renders a usable frame.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from whatif.render.svg import BLACK, is_hex

STATIC_POSES = ("stand", "wave", "hands_on_head", "arms_out", "hold", "point")
ACTIONS = ("clap", "jump", "cheer", "dance", "shrug", "think", "raise_hand", "laugh", "cry", "write")
POSES = STATIC_POSES + ACTIONS
EXPRESSIONS = ("neutral", "happy", "surprised", "worried", "tired", "sad")
HAIR = ("none", "short", "bun", "long", "cap", "curly", "spiky", "pigtails", "ponytail", "bob", "mohawk", "balding")
ACCESSORIES = (None, "glasses", "sunglasses", "tophat", "beanie", "crown", "partyhat", "chefhat", "wizardhat", "cowboyhat",
               "headphones", "bowtie", "tie", "beard", "moustache", "cape", "scarf")
BUILDS = ("average", "tall", "short", "kid", "elder")
HOLDING = (None, "baby", "clipboard", "book", "mug", "phone", "cane", "umbrella", "balloon", "flowers", "microphone")
SETTINGS = (
    "hospital", "street", "classroom", "desert", "home", "office", "forest", "space",
    "kitchen", "bedroom", "playground", "park", "beach", "restaurant",
    "laboratory", "library", "store", "gym", "station", "rooftop", "arctic",
    "bathroom", "garage", "stadium", "airport", "museum", "farm", "underwater",
    "courtroom", "bank", "casino", "haunted_house", "spaceship", "moon", "wedding",
)
WEATHER = ("rain", "snow")
EXTRAS = ("students", "coworkers", "crowd", "passersby", "family")
MAX_PROPS = 8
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
    build: str = "average"   # body shape: tall, short, kid (small, big head), elder (stooped)
    holding: str | None = None
    label: str | None = None
    name: str | None = None  # stable identity across beats; used to match speakers
    seated: bool = False
    depth: float = 0.0       # 0 = foreground, 1 = far back (extras)
    travel: float = 0.0      # px per second across the screen (passersby); 0 = stays put
    extra: bool = False      # background character: no label, no dialogue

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
            accessory=_pick(raw.get("accessory"), ACCESSORIES, None),
            build=_pick(raw.get("build"), BUILDS, d.build),
            holding=_pick(raw.get("holding"), HOLDING, None),
            label=label.strip().upper()[:18] if isinstance(label, str) and label.strip() else None,
            name=str(raw["name"]).strip().upper() if isinstance(raw.get("name"), str) and raw["name"].strip() else None,
            seated=bool(raw.get("seated", False)),
            depth=_number(raw.get("depth"), d.depth, 0.0, 1.0),
            travel=_number(raw.get("travel"), d.travel, -600.0, 600.0),
            extra=bool(raw.get("extra", False)),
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


UNITS = ("seconds", "minutes", "hours", "days", "weeks", "months", "years")


@dataclass(frozen=True)
class TrackerSpec:
    """A stats box that counts a story clock, e.g. DAYS WITHOUT SLEEP 2 -> 3.
    Related figures (the same time in hours, say) are calculated when drawn."""

    label: str
    unit: str
    start: float
    end: float

    @classmethod
    def from_dict(cls, raw: Any) -> "TrackerSpec | None":
        if not isinstance(raw, dict) or not isinstance(raw.get("label"), str) or not raw["label"].strip():
            return None
        try:
            start, end = float(raw.get("from", 0)), float(raw["to"])
        except (KeyError, TypeError, ValueError):
            return None
        if not (0 <= start < 1e9 and 0 <= end < 1e9) or end < start:
            return None
        return cls(raw["label"].strip().upper()[:28], _pick(raw.get("unit"), UNITS, "days"), start, end)


@dataclass(frozen=True)
class ChapterSpec:
    number: int
    heading: str

    @classmethod
    def from_dict(cls, raw: Any) -> "ChapterSpec | None":
        if not isinstance(raw, dict) or not isinstance(raw.get("heading"), str) or not raw["heading"].strip():
            return None
        return cls(int(_number(raw.get("number"), 1, 1, 99)), raw["heading"].strip()[:80])


HOTBAR_ITEMS = ("grass", "dirt", "stone", "wood", "brick", "glass", "sand", "water", "sword", "pickaxe",
                "axe", "shovel", "torch", "apple", "bread", "bucket", "chest", "gem", "bow", "potion", "map")


@dataclass(frozen=True)
class HotbarSpec:
    """A game-style row of up to nine item slots (a generic hotbar, e.g. for 'creative mode in real life')."""

    items: tuple[str, ...]
    selected: int = 0
    label: str = ""

    @classmethod
    def from_dict(cls, raw: Any) -> "HotbarSpec | None":
        if isinstance(raw, list):
            raw = {"items": raw}
        if not isinstance(raw, dict) or not isinstance(raw.get("items"), list):
            return None
        items = tuple(i for i in raw["items"][:9] if i in HOTBAR_ITEMS or i is None)
        if not any(items):
            return None
        label = str(raw.get("label") or "").strip()[:24]
        return cls(items, int(_number(raw.get("selected"), 0, 0, 8)), label)


OVERLAY_KINDS = ("stat", "fact", "time", "place")


@dataclass(frozen=True)
class OverlaySpec:
    """A short on-screen callout: a stated number, a fact, a time skip ("Three days later") or a place."""

    kind: str
    text: str

    @classmethod
    def from_dict(cls, raw: Any) -> "OverlaySpec | None":
        if not isinstance(raw, dict) or raw.get("kind") not in OVERLAY_KINDS or not isinstance(raw.get("text"), str):
            return None
        text = " ".join(raw["text"].split())
        return cls(raw["kind"], text[:60]) if text else None


SFX_NAMES = ("laugh", "rimshot", "record_scratch", "sad_trombone", "boing", "honk", "crash", "cash", "gasp", "cheer",
             "applause", "splat", "slide_up", "slide_down", "boom", "bonk", "sparkle", "doorbell", "quack", "bark")
SFX_AT = ("start", "mid", "end")


@dataclass(frozen=True)
class SfxSpec:
    """A sound effect the director wants in this beat, e.g. a rimshot on the last words."""

    name: str
    at: str = "end"

    @classmethod
    def from_dict(cls, raw: Any) -> "SfxSpec | None":
        if isinstance(raw, str):
            raw = {"name": raw}
        if not isinstance(raw, dict) or raw.get("name") not in SFX_NAMES:
            return None
        return cls(raw["name"], raw.get("at") if raw.get("at") in SFX_AT else "end")


@dataclass(frozen=True)
class PropSpec:
    name: str
    x: float = 0.5
    scale: float = 1.0
    layer: str = "back"  # "back" = behind characters, "front" = in front of them

    @classmethod
    def from_dict(cls, raw: Any) -> "PropSpec | None":
        from whatif.render.props import PROPS

        if isinstance(raw, str):
            raw = {"name": raw}
        if not isinstance(raw, dict) or raw.get("name") not in PROPS:
            return None
        return cls(raw["name"], _number(raw.get("x"), 0.5, 0.0, 1.0), _number(raw.get("scale"), 1.0, 0.4, 2.2),
                   _pick(raw.get("layer"), ("back", "front"), "back"))


@dataclass(frozen=True)
class SceneSpec:
    setting: str = "street"
    time_of_day: str = "day"  # day | night | dusk
    characters: tuple[CharacterSpec, ...] = field(default_factory=tuple)
    caption: str = ""
    highlight: str = ""
    counter: CounterSpec | None = None
    props: tuple[PropSpec, ...] = field(default_factory=tuple)
    extras: str | None = None       # one of EXTRAS: background characters
    extras_count: int = 0  # 0 = the renderer's default for that kind
    title: str | None = None        # big title card shown at the start of this beat
    tracker: TrackerSpec | None = None
    weather: str | None = None      # rain | snow, drawn over outdoor scenes
    chapter: ChapterSpec | None = None  # chapter card shown at the start of this beat
    hotbar: HotbarSpec | None = None    # game-style item bar, top right
    overlay: OverlaySpec | None = None  # short callout, top centre
    sfx: tuple[SfxSpec, ...] = ()       # comedy sound effects (laugh, rimshot, ...)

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
            props=tuple(p for p in (PropSpec.from_dict(r) for r in (raw.get("props") or [])[:MAX_PROPS]) if p)
            if isinstance(raw.get("props"), list) else (),
            extras=_pick(raw.get("extras"), EXTRAS, None),
            extras_count=int(_number(raw.get("extras_count"), 0, 0, 8)),
            title=str(raw["title"]).strip()[:90] if isinstance(raw.get("title"), str) and raw["title"].strip() else None,
            tracker=TrackerSpec.from_dict(raw.get("tracker")),
            weather=_pick(raw.get("weather"), WEATHER, None),
            chapter=ChapterSpec.from_dict(raw.get("chapter")),
            hotbar=HotbarSpec.from_dict(raw.get("hotbar")),
            overlay=OverlaySpec.from_dict(raw.get("overlay")),
            sfx=tuple(x for x in (SfxSpec.from_dict(i) for i in (raw.get("sfx") if isinstance(raw.get("sfx"), list) else [])[:2]) if x),
        )
