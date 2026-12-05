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


def guess_pose(text: str) -> str | None:
    lowered = text.lower()
    for pose, words in POSE_RULES:
        if _has(lowered, words):
            return pose
    return None


def guess_props(text: str, setting: str, limit: int = MAX_AUTO_PROPS) -> list[dict]:
    lowered = text.lower()
    names = [name for name, words in PROP_RULES if _has(lowered, words)]
    if not names:
        names = list(SETTING_PROPS.get(setting, ()))
    names = list(dict.fromkeys(names))[:min(limit, MAX_PROPS)]
    return [{"name": n, "x": SLOTS[i], "scale": 1.0, "layer": "back"} for i, n in enumerate(names)]


def guess_extras(text: str, setting: str) -> str | None:
    lowered = text.lower()
    if _has(lowered, CROWD_WORDS):
        return "crowd"
    if setting == "classroom" or _has(lowered, STUDENT_WORDS) and setting in ("classroom", "playground", "park"):
        return "students" if setting == "classroom" else "crowd"
    if _has(lowered, FAMILY_WORDS) and setting in ("home", "kitchen", "restaurant", "park", "beach", "hospital"):
        return "family"
    if setting in ("street", "park", "beach") or (_has(lowered, PASSERBY_WORDS) and setting == "street"):
        return "passersby"
    if setting == "playground":
        return "crowd"
    return None
