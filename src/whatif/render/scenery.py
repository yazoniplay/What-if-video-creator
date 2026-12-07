"""Keyword rules that turn narration into a setting, props, background people
and an action. Used as the fallback when no model directs a beat, and to fill
in props the model left out, so a "birthday" beat never lands on a street."""

from __future__ import annotations

import re

from whatif.render.spec import MAX_PROPS

# Ordered: the first matching rule wins. Matching is on whole words or word starts.
SETTING_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("courtroom", ("courtroom", "court", "judge", "jury", "lawyer", "lawsuit", "trial", "sued", "verdict")),
    ("casino", ("casino", "gambling", "poker", "slot", "slots", "jackpot", "roulette", "blackjack")),
    ("haunted_house", ("haunted", "ghost", "ghosts", "spooky", "creepy", "seance", "haunting")),
    ("wedding", ("wedding", "bride", "groom", "marry", "married", "marriage", "proposal", "honeymoon")),
    ("spaceship", ("spaceship", "starship", "cockpit", "astronaut", "astronauts", "space station")),
    ("moon", ("moon", "lunar")),
    ("bank", ("bank", "vault", "teller", "robbery", "loan")),
    ("hospital", ("hospital", "delivery room", "operating", "clinic", "ward", "surgery", "ambulance", "doctor", "nurse", "midwife")),
    ("kitchen", ("kitchen", "breakfast", "cooking", "bake", "baking", "oven", "recipe")),
    ("bedroom", ("bedroom", "bedtime", "wake up", "wakes up", "alarm clock", "pillow", "asleep")),
    ("playground", ("playground", "recess", "swing", "seesaw")),
    ("restaurant", ("restaurant", "cafe", "café", "diner", "waiter", "lunch", "menu")),
    ("beach", ("beach", "ocean", "seaside", "shore", "swimming", "tide")),
    ("bathroom", ("bathroom", "shower", "toilet", "bathtub", "washroom", "brushing")),
    ("garage", ("garage", "mechanic", "workshop", "toolbox")),
    ("stadium", ("stadium", "arena", "olympic", "olympics", "sports match", "football match", "world cup")),
    ("airport", ("airport", "flight", "airplane", "boarding", "terminal", "pilot", "luggage")),
    ("museum", ("museum", "gallery", "exhibit", "exhibition", "statue")),
    ("farm", ("farm", "barn", "crops", "harvest", "tractor", "livestock", "cow", "cows")),
    ("underwater", ("underwater", "submarine", "scuba", "coral", "deep sea", "seabed", "ocean floor")),
    ("laboratory", ("laboratory", "lab", "scientist", "scientists", "experiment", "microscope", "petri", "researchers")),
    ("library", ("library", "librarian", "reading room", "study hall")),
    ("store", ("store", "supermarket", "grocery", "shop", "shopping", "mall", "checkout")),
    ("gym", ("gym", "workout", "exercise", "treadmill", "weights", "lifting", "fitness")),
    ("station", ("train", "subway", "metro", "platform", "railway", "bus stop", "commuters")),
    ("rooftop", ("rooftop", "skyscraper", "skyline", "balcony")),
    ("arctic", ("arctic", "antarctic", "glacier", "tundra", "polar", "iceberg")),
    ("classroom", ("classroom", "school", "lecture", "university", "campus", "teacher", "students", "homework")),
    ("office", ("office", "boardroom", "meeting room", "studio", "registry")),
    ("park", ("park", "picnic", "bench", "jogging")),
    ("home", ("home", "living room", "apartment", "house", "dinner", "family", "birthday")),
    ("desert", ("desert", "dune", "canyon", "sahara")),
    ("forest", ("forest", "jungle", "woods", "field", "mountain", "lake", "camping", "campfire")),
    ("space", ("space", "orbit", "mars", "planet", "rocket")),
    ("street", ("street", "city", "road", "highway", "market", "square", "bridge", "sidewalk")),
)

# (prop, keywords). Earlier entries get the better floor slots.
PROP_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("banana_peel", ("banana peel", "slip", "slips", "slipped", "slipping")),
    ("anvil", ("anvil", "anvils")),
    ("piano", ("piano", "pianos")),
    ("toilet", ("toilet", "toilets", "flush", "flushed")),
    ("trampoline", ("trampoline", "trampolines")),
    ("cannon", ("cannon", "cannons", "cannonball")),
    ("ufo", ("ufo", "ufos", "alien", "aliens", "flying saucer", "spaceship", "abducted")),
    ("ghost", ("ghost", "ghosts", "haunted", "spooky")),
    ("couch", ("couch", "sofa")),
    ("bomb", ("bomb", "bombs", "dynamite", "explode", "explodes", "exploding")),
    ("fire", ("fire", "flames", "burning", "burns", "blaze")),
    ("piggybank", ("piggy bank", "savings jar")),
    ("ice_cream", ("ice cream", "gelato", "sundae")),
    ("megaphone", ("megaphone", "loudspeaker", "shouting")),
    ("treasure_chest", ("treasure chest", "chest of gold", "pirate")),
    ("guitar", ("guitar", "guitars", "band", "concert", "serenade")),
    ("clown", ("clown", "clowns", "circus")),
    ("duck", ("duck", "ducks", "duckling", "quack")),
    ("money", ("money", "cash", "dollars", "dollar", "million", "millionaire", "rich", "refund", "paycheck", "bills")),
    ("coins", ("coin", "coins", "gold", "treasure", "jackpot")),
    ("dog", ("dog", "dogs", "puppy", "barking")),
    ("cat", ("cat", "cats", "kitten", "meow")),
    ("pizza", ("pizza", "pizzas")),
    ("burger", ("burger", "burgers", "hamburger", "fries")),
    ("rocket", ("rocket", "rockets", "launchpad", "blast off")),
    ("robot", ("robot", "robots", "android", "automaton")),
    ("heart", ("love", "valentine", "romance", "heartbroken")),
    ("bicycle", ("bike", "bikes", "bicycle", "cycling")),
    ("bus", ("bus", "buses", "school bus")),
    ("key", ("keys", "unlock", "unlocked", "locksmith")),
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
    "laboratory": ("computer", "lightbulb"), "library": ("bookshelf", "lamp"), "store": ("plant",), "gym": ("trophy", "ball"),
    "station": ("bench", "wall_clock"), "rooftop": ("flag",), "arctic": ("tent", "campfire"),
    "bathroom": ("plant",), "garage": ("car",), "stadium": ("flag", "ball"), "airport": ("wall_clock", "bench"),
    "museum": ("plant", "bench"), "farm": ("tree", "fence"), "underwater": (), "courtroom": ("flag",), "bank": ("plant",), "casino": (), "haunted_house": ("ghost",),
    "spaceship": (), "moon": ("flag",), "wedding": ("balloons",),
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
    """Whole-word match for short words ("car" must not match "care"), word-start match for longer ones."""
    return any(re.search(rf"\b{re.escape(w)}\b" if len(w) <= 4 else rf"\b{re.escape(w)}", text) for w in words)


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


_TIME_SKIP = re.compile(
    r"\b((?:(?:a|one|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+(?:days?|weeks?|months?|years?|hours?)"
    r"\s+(?:later|after)|the next (?:morning|day|week|month|year)|(?:by|on) day (?:\w+)|later that (?:day|night|week)"
    r"|(?:a|one) (?:week|month|year) (?:on|later)))", re.I)


def guess_time_skip(text: str) -> str | None:
    """The phrase that jumps the story forward ("three days later"), capitalised for the screen, or None."""
    found = _TIME_SKIP.search(text)
    if not found:
        return None
    phrase = found.group(1).strip()
    return phrase[0].upper() + phrase[1:]


GAME_WORDS = ("hotbar", "inventory", "creative mode", "survival mode", "crafting", "minecraft", "blocks", "pickaxe")
GAME_HOTBAR = ("pickaxe", "sword", "axe", "shovel", "grass", "stone", "wood", "torch", "apple")


GAME_VIDEO_WORDS = ("minecraft", "hotbar", "creative mode", "survival mode", "video game", "videogame", "respawn")


def is_game_video(title: str, narrations: list[str]) -> bool:
    """True only for videos about a video game: a game word in the title, or in at least two beats."""
    if _has(title.lower(), GAME_VIDEO_WORDS):
        return True
    return sum(_has(n.lower(), GAME_VIDEO_WORDS) for n in narrations) >= 2


def guess_hotbar(text: str) -> dict | None:
    """A default item bar when a game video's narration is about its inventory or building blocks."""
    if not _has(text.lower(), GAME_WORDS):
        return None
    return {"items": list(GAME_HOTBAR), "selected": 0}


def guess_pose(text: str) -> str | None:
    lowered = text.lower()
    for pose, words in POSE_RULES:
        if _has(lowered, words):
            return pose
    return None


INDOOR = ("home", "kitchen", "bedroom", "classroom", "office", "restaurant", "hospital", "laboratory", "library", "store", "gym",
          "bathroom", "garage", "museum", "airport", "courtroom", "bank", "casino", "haunted_house", "spaceship", "wedding")
# Where each prop makes sense. A prop not listed here fits anywhere.
PROP_SETTINGS: dict[str, tuple[str, ...]] = {
    "toilet": ("bathroom", "home", "airport", "station", "street", "restaurant"),
    "trampoline": ("park", "playground", "home", "street", "gym", "farm"),
    "ufo": ("street", "park", "farm", "forest", "desert", "beach", "rooftop", "playground", "arctic", "stadium"),
    "couch": ("home", "bedroom", "office", "library", "airport", "station"),
    "ghost": ("haunted_house", "home", "bedroom", "library", "museum", "hospital", "garage", "classroom", "office"),
    "piano": ("home", "classroom", "museum", "restaurant", "stadium", "street", "park"),
    "bed": ("bedroom", "hospital", "home"), "crib": ("home", "bedroom", "hospital"),
    "highchair": ("home", "kitchen"), "fridge": ("kitchen", "home", "restaurant"),
    "stove": ("kitchen", "home", "restaurant"), "tv": ("home", "bedroom", "restaurant"),
    "bookshelf": ("classroom", "office", "home", "bedroom", "library"), "lockers": ("classroom",),
    "computer": ("office", "classroom", "home", "bedroom", "laboratory", "library"), "podium": ("office", "classroom"),
    "car": ("street", "park", "garage"), "fence": ("farm", "park", "street", "playground"), "traffic_light": ("street",), "house": ("street", "park", "playground"),
    "swing": ("playground", "park"), "slide": ("playground", "park"),
    "bench": ("park", "street", "playground", "station"), "tree": ("park", "forest", "playground", "street", "beach"),
    "campfire": ("forest", "beach", "desert", "arctic"), "tent": ("forest", "beach", "desert", "arctic"),
    "ball": ("playground", "park", "beach", "gym"), "umbrella": ("beach", "street", "park", "station", "rooftop"),
    "trophy": ("office", "classroom", "home", "playground", "street", "gym"),
    "flag": ("office", "classroom", "street", "park", "rooftop", "station"), "table": INDOOR, "chair": INDOOR, "desk": ("classroom", "office"),
    "alarm_clock": ("bedroom", "home", "office"), "wall_clock": INDOOR + ("station",), "coffee": ("kitchen", "office", "restaurant", "home"),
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


def named_props(text: str, setting: str) -> list[str]:
    """Props the narration names outright (no setting dressing)."""
    lowered = text.lower()
    return [name for name, words in PROP_RULES if _has(lowered, words) and fits(name, setting)]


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
                  "beach": "passersby", "playground": "crowd", "hospital": "passersby", "restaurant": "passersby",
                  "laboratory": "coworkers", "library": "students", "store": "passersby", "gym": "passersby", "station": "passersby",
                  "stadium": "crowd", "airport": "passersby", "museum": "passersby", "courtroom": "crowd", "casino": "crowd",
                  "wedding": "family", "bank": "passersby"}

# Other places that suit a story currently set in a given one, to break up long runs in one room.
VARIETY = {
    "office": ("laboratory", "library", "station", "rooftop", "restaurant", "store"),
    "home": ("kitchen", "bedroom", "park", "store"), "bedroom": ("home", "kitchen", "park"),
    "kitchen": ("home", "restaurant", "store"), "classroom": ("library", "playground", "park", "gym"),
    "hospital": ("laboratory", "home", "street"), "laboratory": ("hospital", "office", "library"),
    "street": ("station", "park", "store", "rooftop"), "park": ("street", "playground", "beach", "station"),
    "library": ("classroom", "office", "home"), "store": ("street", "home", "restaurant"),
    "gym": ("park", "street", "home"), "station": ("street", "rooftop", "office"),
    "rooftop": ("street", "station", "park"), "beach": ("park", "street", "restaurant"),
    "restaurant": ("street", "home", "kitchen"), "playground": ("park", "street", "classroom"),
    "bathroom": ("bedroom", "home", "kitchen"), "garage": ("home", "street", "store"),
    "stadium": ("street", "gym", "park"), "airport": ("station", "street", "store"),
    "museum": ("library", "street", "classroom"), "farm": ("forest", "park", "home"), "underwater": ("beach", "laboratory"),
    "courtroom": ("office", "street", "home"), "bank": ("street", "office", "store"), "casino": ("street", "restaurant", "home"),
    "haunted_house": ("home", "forest", "bedroom"), "spaceship": ("moon", "space", "laboratory"), "moon": ("spaceship", "space", "laboratory"),
    "wedding": ("restaurant", "park", "home"),
}

OFFICE_WORDS = ("office", "boss", "meeting", "desk", "coworker", "coworkers", "colleague", "colleagues", "work", "job",
                "company", "manager", "email", "emails", "paperwork", "salary", "employee", "employees", "career")


def office_fits(text: str) -> bool:
    """True when the narration is actually about an office or work."""
    return _has(text.lower(), OFFICE_WORDS)


def vary(setting: str, index: int) -> str:
    """A different, plausible place to move the scene to, rotating with the beat number."""
    options = VARIETY.get(setting)
    return options[index % len(options)] if options else setting


def guess_extras(text: str, setting: str, index: int = 0) -> str | None:
    lowered = text.lower()
    if _has(lowered, CROWD_WORDS):
        return "crowd"
    if _has(lowered, FAMILY_WORDS) and setting in ("home", "kitchen", "restaurant", "park", "beach", "hospital"):
        return "family"
    if index % 3 == 2:  # every third beat stays a quiet two-shot
        return None
    return DEFAULT_EXTRAS.get(setting)
