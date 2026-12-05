"""Keyword rules that turn narration into a setting, props, background people
and an action. Used as the fallback when no model directs a beat, and to fill
in props the model left out, so a "birthday" beat never lands on a street."""

from __future__ import annotations

import re

from whatif.render.spec import MAX_PROPS

# Ordered: the first matching rule wins. Matching is on whole words or word starts.
SETTING_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("hospital", ("hospital", "delivery room", "operating", "clinic", "ward", "surgery", "ambulance", "doctor", "nurse", "midwife")),
    ("kitchen", ("kitchen", "breakfast", "cooking", "bake", "baking", "oven", "recipe")),
    ("bedroom", ("bedroom", "bedtime", "wake up", "wakes up", "alarm clock", "pillow", "asleep")),
    ("playground", ("playground", "recess", "swing", "seesaw")),
    ("restaurant", ("restaurant", "cafe", "café", "diner", "waiter", "lunch", "menu")),
    ("beach", ("beach", "ocean", "seaside", "shore", "swimming", "tide")),
    ("classroom", ("classroom", "school", "lecture", "university", "campus", "teacher", "students", "homework")),
    ("office", ("office", "boardroom", "meeting room", "laboratory", "lab", "bank", "courtroom", "studio", "registry")),
    ("park", ("park", "picnic", "bench", "jogging")),
    ("home", ("home", "living room", "apartment", "house", "dinner", "family", "birthday")),
    ("desert", ("desert", "dune", "canyon", "sahara")),
    ("forest", ("forest", "jungle", "woods", "farm", "field", "mountain", "lake", "camping", "campfire")),
    ("space", ("space", "orbit", "moon", "mars", "station", "planet", "rocket")),
    ("street", ("street", "city", "road", "highway", "airport", "market", "square", "stadium", "bridge", "sidewalk")),
)

# (prop, keywords). Earlier entries get the better floor slots.
PROP_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("cake", ("birthday", "cake", "candle", "candles")),
    ("balloons", ("balloon", "balloons", "party", "celebrate", "celebration")),
    ("gift", ("gift", "gifts", "present", "presents")),
    ("alarm_clock", ("alarm", "wake up", "wakes up", "snooze", "oversleep", "overslept")),
    ("wall_clock", ("clock", "o'clock", "midnight", "hours pass", "deadline", "late at night")),
    ("hourglass", ("hourglass", "running out of time", "countdown", "timer", "ticking")),
    ("coffee", ("coffee", "caffeine", "espresso", "energy drink", "tea")),
    ("calendar", ("calendar", "schedule", "weeks", "months", "day three", "day four", "day five")),
    ("lightbulb", ("idea", "insight", "eureka", "realize", "realise", "breakthrough")),
    ("trophy", ("trophy", "champion", "winner", "medal")),
    ("podium", ("podium", "speech", "keynote", "stage")),
    ("campfire", ("campfire", "camping", "bonfire")),
    ("tent", ("tent", "camping")),
    ("crib", ("crib", "newborn", "baby")),
    ("highchair", ("highchair", "high chair", "toddler")),
    ("tv", ("tv", "television", "cartoon", "movie")),
    ("computer", ("computer", "laptop", "internet", "online", "software", "screen")),
    ("car", ("car", "cars", "driving", "drive", "traffic")),
    ("traffic_light", ("traffic light", "crossing", "intersection")),
    ("bookshelf", ("library", "books", "reading", "novel")),
    ("lockers", ("locker", "lockers", "hallway")),
    ("fridge", ("fridge", "refrigerator", "groceries", "leftovers")),
    ("stove", ("stove", "boil", "boiling", "frying")),
    ("bed", ("bed", "bedtime", "sleep", "sleeping")),
    ("swing", ("swing", "swings")),
    ("slide", ("slide", "slides")),
    ("bench", ("bench", "picnic")),
    ("tree", ("tree", "trees")),
    ("ball", ("ball", "soccer", "football", "basketball")),
    ("umbrella", ("rain", "umbrella", "storm")),
    ("flag", ("flag", "country", "nation", "anthem")),
    ("house", ("neighborhood", "suburb", "village")),
    ("lamp", ("lamp", "lamplight")),
    ("blocks", ("blocks", "toy", "toys")),
)

# Setting-appropriate dressing used when the narration names no object.
SETTING_PROPS: dict[str, tuple[str, ...]] = {
    "street": ("traffic_light", "car"), "classroom": ("bookshelf", "plant"), "home": ("lamp", "plant"),
    "kitchen": ("fridge",), "bedroom": ("bed", "lamp"), "playground": ("swing", "slide"),
    "park": ("bench", "tree"), "beach": ("umbrella",), "restaurant": ("plant", "lamp"),
    "office": ("computer", "plant"), "forest": ("campfire",), "hospital": (),
}
SLOTS = (0.12, 0.88, 0.30, 0.70, 0.5, 0.2, 0.8, 0.4)  # x fractions along the floor, outermost first
MAX_AUTO_PROPS = 3

CROWD_WORDS = ("crowd", "audience", "fans", "cheer", "cheering", "applause", "celebrate", "celebration",
               "party", "concert", "protest", "rally", "festival", "stadium", "parade")
STUDENT_WORDS = ("students", "classmates", "class", "pupils", "school", "classroom", "lecture")
FAMILY_WORDS = ("family", "relatives", "grandparents", "cousins", "birthday", "reunion", "wedding")
PASSERBY_WORDS = ("city", "street", "sidewalk", "commute", "pedestrians", "busy", "market", "airport", "strangers", "everyone")

POSE_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("clap", ("clap", "applaud", "applause")),
    ("jump", ("jump", "leap", "bounce", "hop")),
    ("cheer", ("cheer", "celebrate", "celebration", "hooray", "victory", "wins", "won")),
    ("dance", ("dance", "dancing")),
    ("shrug", ("shrug", "unsure", "who knows", "no idea", "not sure")),
    ("raise_hand", ("raises her hand", "raises his hand", "raise a hand", "raised hand", "asks a question", "question")),
    ("think", ("think", "wonder", "idea", "imagine", "consider", "ponder")),
    ("laugh", ("laugh", "funny", "giggle", "joke", "hilarious")),
    ("cry", ("cry", "cries", "crying", "tears", "weep", "sob")),
    ("write", ("write", "writing", "notes", "homework", "essay", "exam")),
)


def _has(text: str, words: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(w)}", text) for w in words)


def guess_setting(text: str) -> str | None:
    lowered = text.lower()
    for setting, words in SETTING_RULES:
        if _has(lowered, words):
            return setting
    return None


HOLD_RULES = (
    ("mug", ("coffee", "caffeine", "espresso", "tea", "mug")),
    ("phone", ("phone", "smartphone", "texting", "scrolling", "notification", "message", "smartwatch")),
)


def guess_holding(text: str) -> str | None:
    lowered = text.lower()
    for item, words in HOLD_RULES:
        if _has(lowered, words):
            return item
    return None


EXPRESSION_RULES = (
    ("tired", ("tired", "exhausted", "exhaustion", "sleepless", "yawn", "fatigue", "drowsy", "sleep-deprived", "sleep deprived", "burnout")),
    ("sad", ("sad", "grief", "crying", "lonely", "mourn", "heartbreak", "devastated")),
)


def guess_expression(text: str) -> str | None:
    lowered = text.lower()
    for name, words in EXPRESSION_RULES:
        if _has(lowered, words):
            return name
    return None


WEATHER_RULES = (
    ("snow", ("snow", "blizzard", "snowfall", "frozen", "ice age")),
    ("rain", ("rain", "storm", "downpour", "drizzle", "monsoon", "flood")),
)


def guess_weather(text: str) -> str | None:
    lowered = text.lower()
    for kind, words in WEATHER_RULES:
        if _has(lowered, words):
            return kind
    return None


def guess_pose(text: str) -> str | None:
    lowered = text.lower()
    for pose, words in POSE_RULES:
        if _has(lowered, words):
            return pose
    return None


INDOOR = ("home", "kitchen", "bedroom", "classroom", "office", "restaurant", "hospital")
# Where each prop makes sense. A prop not listed here fits anywhere.
PROP_SETTINGS: dict[str, tuple[str, ...]] = {
    "bed": ("bedroom", "hospital", "home"), "crib": ("home", "bedroom", "hospital"),
    "highchair": ("home", "kitchen"), "fridge": ("kitchen", "home", "restaurant"),
    "stove": ("kitchen", "home", "restaurant"), "tv": ("home", "bedroom", "restaurant"),
    "bookshelf": ("classroom", "office", "home", "bedroom"), "lockers": ("classroom",),
    "computer": ("office", "classroom", "home", "bedroom"), "podium": ("office", "classroom"),
    "car": ("street", "park"), "traffic_light": ("street",), "house": ("street", "park", "playground"),
    "swing": ("playground", "park"), "slide": ("playground", "park"),
    "bench": ("park", "street", "playground"), "tree": ("park", "forest", "playground", "street", "beach"),
    "campfire": ("forest", "beach", "desert"), "tent": ("forest", "beach", "desert"),
    "ball": ("playground", "park", "beach"), "umbrella": ("beach", "street", "park"),
    "trophy": ("office", "classroom", "home", "playground", "street"),
    "flag": ("office", "classroom", "street", "park"), "table": INDOOR, "chair": INDOOR, "desk": ("classroom", "office"),
    "alarm_clock": ("bedroom", "home", "office"), "wall_clock": INDOOR, "coffee": ("kitchen", "office", "restaurant", "home"),
    "hourglass": INDOOR + ("street", "park"), "calendar": ("office", "classroom", "home", "kitchen", "bedroom"),
    "lightbulb": INDOOR,
    "lamp": INDOOR, "plant": INDOOR, "blocks": ("home", "classroom", "playground", "bedroom"),
}


def fits(name: str, setting: str) -> bool:
    return setting in PROP_SETTINGS.get(name, (setting,))


def slots_for(index: int, clear_of: list[float], gap: float = 0.13) -> list[float]:
    """Floor positions for props, alternating sides between beats and avoiding the cast."""
    order = list(SLOTS)
    if index % 2:
        order[0], order[1] = order[1], order[0]
    free = [x for x in order if all(abs(x - c) > gap for c in clear_of)]
    return free or [order[0]]


def place(names: list[str], index: int, clear_of: list[float]) -> list[dict]:
    slots = slots_for(index, clear_of)
    return [{"name": n, "x": slots[i % len(slots)], "scale": 1.0, "layer": "back"} for i, n in enumerate(names)]


def guess_props(text: str, setting: str, index: int = 0, clear_of: list[float] | None = None,
                limit: int = MAX_AUTO_PROPS) -> list[dict]:
    lowered = text.lower()
    names = [name for name, words in PROP_RULES if _has(lowered, words) and fits(name, setting)]
    if not names:
        names = [n for n in SETTING_PROPS.get(setting, ()) if fits(n, setting)]
        if names:  # dress the set with one item, alternating between beats
            names = [names[index % len(names)]]
    names = list(dict.fromkeys(names))[:min(limit, MAX_PROPS, len(slots_for(index, clear_of or [])))]
    return place(names, index, clear_of or [])


# Background people most scenes would have, unless the moment is intimate.
DEFAULT_EXTRAS = {"classroom": "students", "office": "coworkers", "street": "passersby", "park": "passersby",
                  "beach": "passersby", "playground": "crowd", "hospital": "passersby", "restaurant": "passersby"}


def guess_extras(text: str, setting: str, index: int = 0) -> str | None:
    lowered = text.lower()
    if _has(lowered, CROWD_WORDS):
        return "crowd"
    if _has(lowered, FAMILY_WORDS) and setting in ("home", "kitchen", "restaurant", "park", "beach", "hospital"):
        return "family"
    if index % 3 == 2:  # every third beat stays a quiet two-shot
        return None
    return DEFAULT_EXTRAS.get(setting)
