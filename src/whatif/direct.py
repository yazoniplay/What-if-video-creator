"""Art direction: turn script beats into scene specs for the renderer.

Two model passes keep the look consistent across a long video:
1. a cast sheet fixes each recurring character's outfit and voice mapping once;
2. beats are directed in small batches (setting, time of day, poses, moods).

Who appears, where they stand and which way they face are decided here in
code, not by the model, so a weak model reply can never break a scene. If a
batch cannot be directed, it falls back to keyword rules and says so.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from whatif import announce, llm
from whatif.config import Settings
from whatif.render import scenery
from whatif.render.spec import ACCESSORIES, BUILDS, EXPRESSIONS, EXTRAS, WEATHER, HAIR, HOLDING, HOTBAR_ITEMS, MAX_PROPS, POSES, SETTINGS, UNITS, CharacterSpec, HotbarSpec, OverlaySpec, SfxSpec
from whatif.render.props import PROPS
from whatif.script import ScriptError, _ask, _extract_json

BATCH_SIZE = 10
SFX_GAP = 2           # at least this many beats between sound-effect beats
LAUGH_GAP = 4         # and between laugh tracks / rimshots
OVERLAY_GAP = 3       # at least this many beats between two overlays
MAX_SHARE = 0.25      # no single place for more than this share of the beats
MAX_RUN = 3          # beats in a row allowed in the same place
SPEAKERS = ("girl_1", "girl_2", "girl_3", "boy_1", "boy_2")
CAPTION_WORDS = 9

# Distinct, muted outfit colours used when the model gives none.
_FALLBACK_OUTFITS = ("#451f3e", "#40562f", "#439c8c", "#c2563f", "#3a4a6b", "#d9a441", "#8a4f7d")

CAST_PROMPT = """You are the art director of a flat 2D animated explainer using
round-headed stick figures. Given the characters that appear in the video and
the dialogue speaker IDs, return ONLY a JSON object, no prose and no code fences:
{"cast": [{
  "name": string,          // copied EXACTLY from the character list
  "outfit": "#rrggbb",     // torso colour, muted, clearly different per character
  "pants": "#rrggbb",
  "hair": "none|short|bun|long|cap|curly|spiky|pigtails|ponytail|bob|mohawk|balding",
  "hair_color": "#rrggbb",
  "accessory": "none|glasses|sunglasses|tophat|beanie|crown|partyhat|chefhat|wizardhat|cowboyhat|headphones|bowtie|tie|beard|moustache|cape|scarf",
  "build": "average|tall|short|kid|elder",
  "voice": "girl_1|girl_2|girl_3|boy_1|boy_2|null"
}]}
Rules:
- One entry for every listed character, no extras.
- Give each dialogue speaker ID to at most one character, and each character at
  most one voice. Match gender and role to the speaker ID where it is obvious
  (girl_* for female characters, boy_* for male). Use null for silent characters.
- A character who speaks must be given a voice.
- Make the cast visually distinct and fitting: a child is "kid", a grandparent is
  "elder" (with a cane later), a chef gets "chefhat", a king "crown", a wizard
  "wizardhat", a boss "tie", a hero "cape". Vary hair and builds across the cast;
  do not give everyone the same look."""

SCENE_PROMPT = """You are the art director of a flat 2D animated explainer using
round-headed stick figures. For EACH numbered beat choose how it looks. Return
ONLY a JSON object, no prose and no code fences:
{"scenes": [{
  "setting": "%s",
  "time_of_day": "day|dusk|night",
  "characters": [{"name": string, "pose": "%s", "expression": "%s", "holding": "baby|clipboard|book|mug|phone|null"}],
  "props": [{"name": "%s"}],
  "extras": "%s|null",
  "weather": "rain|snow|null",
  "sfx": [{"name": "laugh|rimshot|record_scratch|sad_trombone|boing|honk|crash|cash|gasp|cheer|applause|splat|slide_up|slide_down|boom|bonk|sparkle|doorbell", "at": "start|mid|end"}] | null,
  "overlay": {"kind": "stat|fact|time|place", "text": string} | null,
  "hotbar": {"items": [up to 9 of: %s or null], "selected": 0-8, "label": "short text"} | null,
  "counter": {"label": string, "from": number, "to": number} | null
}]}
Rules:
- Exactly one entry per beat, in order. Use only the character names listed for
  that beat, each at most once.
- The picture must match the narration. A birthday is "home" with a cake and
  balloons, a school scene is "classroom" with students, breakfast is "kitchen".
  "props" lists up to 3 objects the narration actually mentions or implies;
  use [] when none fit. "extras" adds background people: "students" in a
  classroom, "coworkers" in an office, "crowd" for parties, sport or cheering, "passersby" on streets
  and in parks, "family" at gatherings; null when the scene is intimate.
- Vary the action: use clap, jump, cheer, dance, shrug, think, raise_hand,
  laugh, cry or write when the beat describes it, not only stand, wave or point.
- Pick the setting that best matches the beat's location. There are many
  places, so use the specific one (laboratory, library, store, gym, station,
  rooftop, arctic, bathroom, garage, stadium, airport, museum, farm, underwater,
  courtroom, bank, casino, haunted_house, spaceship, moon, wedding,
  kitchen, bedroom, park and so on). "office" is only for an
  actual office; if the place is not covered, choose the closest by mood.
- Do not stay in one place for more than three beats in a row: move to another
  fitting place when the story allows it.
- Keep the setting and time of day steady between neighbouring beats unless the
  story moves.
- "counter" shows a number counting up on screen. Use it only when the beat's
  narration states that number in digits (for example "259 words"); "to" must be
  exactly that number and "label" a short name for it ("WORDS LEARNED"). Never
  invent or estimate a number. Otherwise use null.
- Pose and expression should match what happens in the beat. Use "baby",
  "clipboard", "book", "mug" or "phone" only when the beat clearly involves that object.
- "sfx" adds comedy sound effects, at most one beat in two and null elsewhere. Put
  "laugh" or "rimshot" at "end" after a punchline; "record_scratch" at "start" of a
  sudden reveal; "sad_trombone" on a failure; "boing" for springy or silly moves;
  "crash", "splat" or "bonk" on an impact; "gasp" on a shock; "cash" for money;
  "honk" for a clown or car; "boom" for an explosion; "sparkle" for magic.
- "overlay" is a short on-screen callout and must be RARE: at most one beat in
  five, null for all the others. Use "time" for a jump in time ("Three days later"),
  "place" when the story arrives somewhere named, "stat" for ONE number the
  narration itself states (text like "8 billion people"), "fact" for a short
  fact worth underlining (under 8 words). Never invent a figure.
- "hotbar" is a game-style item bar. Use it ONLY when the video is about a video game
  mechanic (creative mode, building with blocks, an inventory). Then show it on every
  such beat with the same items, moving "selected" to the tool or block the beat uses.
  Otherwise null.""" % (
    "|".join(SETTINGS), "|".join(POSES), "|".join(EXPRESSIONS), "|".join(PROPS), "|".join(EXTRAS), "|".join(HOTBAR_ITEMS),
)


TRACKER_PROMPT = """You design the on-screen stats box of a "what if" explainer video. Given the
video title and its beats, decide whether the story has ONE natural clock that
runs through it, such as "DAYS WITHOUT SLEEP" for a video about never sleeping,
"YEARS WITHOUT SUN" or "HOURS SINCE THE LAUNCH". Return ONLY a JSON object:
{"tracker": {"label": "SHORT UPPERCASE LABEL", "unit": "%s"} | null}
Use null when nothing sensible counts up over time (a one-off event, an
explainer of a fact). The label is at most four words and names what is being
counted, not the topic.""" % "|".join(UNITS)

ELAPSED_RULE = """
- The user message names a "Tracker". Add to each entry "elapsed": the total time
  on that tracker, in its unit, reached by the END of the beat. Use a number only
  when the narration states or clearly implies how much time has passed (for
  example "by day three" is 3 in days, "after a week" is 7 in days); otherwise
  null. Never decrease it and never invent a figure."""


def _key(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip()).upper()


def guess_setting(text: str) -> str:
    return scenery.guess_setting(text) or "street"


def _characters_of(beats: list[dict]) -> list[str]:
    seen: dict[str, str] = {}
    for beat in beats:
        for name in beat.get("characters") or []:
            if isinstance(name, str) and name.strip():
                seen.setdefault(_key(name), name.strip())
    return list(seen)


def _speaker_hints(beats: list[dict]) -> dict[str, list[dict]]:
    """For each speaker ID: the characters present when it speaks and a sample line."""
    hints: dict[str, list[dict]] = {}
    for beat in beats:
        present = [_key(n) for n in beat.get("characters") or [] if isinstance(n, str)]
        for line in beat.get("dialogue") or []:
            speaker = line.get("speaker")
            if speaker in SPEAKERS:
                hints.setdefault(speaker, []).append({"present": present, "line": str(line.get("text", ""))[:80]})
    return {s: h[:4] for s, h in hints.items()}


def _parse_cast(reply: str, names: list[str]) -> dict[str, dict]:
    data = _extract_json(reply)
    rows = data.get("cast")
    if not isinstance(rows, list):
        raise ScriptError("'cast' must be a list")
    cast: dict[str, dict] = {}
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("name"), str) and _key(row["name"]) in names:
            cast.setdefault(_key(row["name"]), row)
    return cast


def build_cast(settings: Settings, beats: list[dict], log: Callable[[str], None]) -> dict[str, dict]:
    """Return {NAME: style dict} with a voice (speaker ID or None) per character."""
    names = _characters_of(beats)
    hints = _speaker_hints(beats)
    raw: dict[str, dict] = {}
    if names:
        user = ("Characters: " + ", ".join(names) + "\nDialogue speakers and where they speak:\n"
                + "\n".join(f"- {s}: {h}" for s, h in hints.items()))
        try:
            raw = _ask(settings, CAST_PROMPT, user, lambda reply: _parse_cast(reply, names))
        except (ScriptError, llm.LLMError) as error:
            log(f"Cast pass failed ({error}); using fallback outfits and voices")
    cast: dict[str, dict] = {}
    taken: set[str] = set()
    for index, name in enumerate(names):
        row = dict(raw.get(name, {}))
        row.setdefault("outfit", _FALLBACK_OUTFITS[index % len(_FALLBACK_OUTFITS)])
        row["hair"] = row["hair"] if row.get("hair") in HAIR else "short"
        if row.get("accessory") not in ACCESSORIES:
            row["accessory"] = None
        if row.get("build") not in BUILDS:
            row["build"] = "average"
        voice = row.get("voice")
        if voice in SPEAKERS and voice not in taken:
            taken.add(voice)
            row["voice"] = voice
        else:
            row["voice"] = None
        cast[name] = row
    _assign_unvoiced_speakers(cast, hints, taken)
    return cast


def _assign_unvoiced_speakers(cast: dict[str, dict], hints: dict[str, list[dict]], taken: set[str]) -> None:
    """Give any speaker the model left out to the character most often present when it speaks."""
    for speaker, uses in hints.items():
        if speaker in taken:
            continue
        counts: dict[str, int] = {}
        for use in uses:
            for name in use["present"]:
                if name in cast and cast[name]["voice"] is None:
                    counts[name] = counts.get(name, 0) + 1
        if counts:
            winner = max(counts, key=counts.get)
            cast[winner]["voice"] = speaker
            taken.add(speaker)


def _parse_scenes(reply: str, count: int) -> list[dict]:
    rows = _extract_json(reply).get("scenes")
    if not isinstance(rows, list) or len(rows) != count:
        raise ScriptError(f"expected exactly {count} scenes, got {len(rows) if isinstance(rows, list) else 'none'}")
    return [row if isinstance(row, dict) else {} for row in rows]


def build_tracker(settings: Settings, title: str, beats: list[dict], log: Callable[[str], None]) -> dict | None:
    """One small model call: is there a story clock worth showing, and what is it called?"""
    outline = "\n".join(f"- {str(b.get('narration', ''))[:110]}" for b in beats[:24])
    try:
        raw = _ask(settings, TRACKER_PROMPT, f"Title: {title}\nBeats:\n{outline}",
                   lambda reply: _extract_json(reply).get("tracker"))
    except (ScriptError, llm.LLMError) as error:
        log(f"Stats box skipped ({error})")
        return None
    if not isinstance(raw, dict) or not isinstance(raw.get("label"), str) or not raw["label"].strip():
        return None
    unit = raw.get("unit") if raw.get("unit") in UNITS else "days"
    return {"label": raw["label"].strip().upper()[:28], "unit": unit}


def _direct_batch(settings: Settings, batch: list[dict], log: Callable[[str], None],
                  tracker: dict | None = None) -> list[dict]:
    lines = []
    for i, beat in enumerate(batch, start=1):
        names = ", ".join(beat.get("characters") or []) or "none"
        lines.append(f"{i}. setting: {beat.get('setting', '')} | characters: {names} | narration: {beat.get('narration', '')}")
    prompt, user = SCENE_PROMPT, "\n".join(lines)
    if tracker:
        prompt += ELAPSED_RULE
        user = f"Tracker: {tracker['label']} (unit: {tracker['unit']})\n" + user
    try:
        return _ask(settings, prompt, user, lambda reply: _parse_scenes(reply, len(batch)))
    except (ScriptError, llm.LLMError) as error:
        log(f"Art direction failed for a batch of {len(batch)} beats ({error}); using keyword rules")
        return [{} for _ in batch]


def _caption(narration: str, emphasis: list[str]) -> tuple[str, str]:
    """Pick the clause that holds the emphasised word, trimmed to a short caption.

    A stopgap until captions are timed to the spoken words.
    """
    clauses = [c.strip() for c in re.split(r"(?<=[.;:!?])\s+|,\s+", narration) if c.strip()]
    flat = lambda text: re.sub(r"\W+", " ", text.lower()).strip()  # noqa: E731
    for phrase in emphasis:
        for clause in clauses:
            if f" {flat(phrase)} " in f" {flat(clause)} ":
                return _trim(clause, phrase), phrase
    return _trim(clauses[0], "") if clauses else "", ""


def _trim(clause: str, phrase: str) -> str:
    words = clause.split()
    if len(words) <= CAPTION_WORDS:
        return clause.rstrip(",;:")
    target = flat_words(phrase)
    start = 0
    for i in range(len(words)):
        if flat_words(" ".join(words[i:i + max(1, len(target))])) == target and target:
            start = min(i, len(words) - CAPTION_WORDS)
            break
    return " ".join(words[start:start + CAPTION_WORDS]).rstrip(",;:")


def flat_words(text: str) -> list[str]:
    return re.sub(r"[^\w']+", " ", text.lower()).split()


def _props(raw: Any, narration: str, setting: str, index: int = 0, clear_of: list[float] | None = None) -> list[dict]:
    """Model-chosen props when valid, plus anything the narration names that it left out."""
    names: list[str] = []
    if isinstance(raw, list):
        for item in raw:
            name = item.get("name") if isinstance(item, dict) else item
            if isinstance(name, str) and name in PROPS and name not in names and scenery.fits(name, setting):
                names.append(name)
    if not names:
        return scenery.guess_props(narration, setting, index, clear_of)
    for named in scenery.named_props(narration, setting):  # things the narration says that the model left out
        if named not in names:
            names.append(named)
    return scenery.place(names[:scenery.MAX_AUTO_PROPS], index, clear_of or [])


def _overlay(raw: object, narration: str) -> dict | None:
    """A valid callout, or None. A "stat" must quote a number the narration actually says."""
    spec = OverlaySpec.from_dict(raw)
    if not spec:
        return None
    if spec.kind == "stat":
        said = {d.replace(",", "") for d in re.findall(r"\d[\d,.]*", narration)}
        shown = {d.replace(",", "").rstrip(".") for d in re.findall(r"\d[\d,.]*", spec.text)}
        if not shown or not shown <= said:
            return None
    return {"kind": spec.kind, "text": spec.text}


def _tracker_levels(count: int, stated: dict[int, float]) -> list[float]:
    """The clock at the END of every beat. Beats with a stated time use it; the ones in
    between ramp evenly towards the next stated time, so the box keeps ticking instead
    of freezing until the narration mentions time again. After the last stated time it holds."""
    levels = [0.0] * count
    known = sorted(stated)
    previous_index, previous_value = 0, 0.0
    for index in range(count):
        if index in stated:
            previous_index, previous_value = index, stated[index]
            levels[index] = previous_value
            continue
        following = next((k for k in known if k > index), None)
        if following is None:
            levels[index] = previous_value
        else:
            span = following - previous_index
            levels[index] = previous_value + (stated[following] - previous_value) * (index - previous_index) / span
    return levels


def _layout(count: int) -> list[float]:
    if count == 1:
        return [0.5]
    low, high = (0.3, 0.7) if count == 2 else (0.2, 0.8)
    return [low + (high - low) * i / (count - 1) for i in range(count)]


def _valid_counter(counter: Any, narration: str) -> dict | None:
    """A counter is kept only if its final number is written in the narration."""
    if not isinstance(counter, dict) or not isinstance(counter.get("label"), str):
        return None
    try:
        target = float(counter["to"])
    except (KeyError, TypeError, ValueError):
        return None
    if target != target or abs(target) >= 1e12:
        return None
    digits = re.findall(r"\d[\d,]*(?:\.\d+)?", narration)
    spoken = {float(d.replace(",", "")) for d in digits if d.replace(",", "").replace(".", "", 1).isdigit()}
    if target not in spoken:
        return None
    start = counter.get("from", 0)
    return {"label": counter["label"], "from": start if isinstance(start, (int, float)) else 0, "to": target}


def _pick(value: Any, allowed: tuple, default: Any) -> Any:
    return value if value in allowed else default


def direct_scenes(settings: Settings, script: dict, log: Callable[[str], None] | None = None) -> dict:
    say = log or (lambda _m: None)
    beats = script.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ScriptError("Script has no beats")
    title = str(script.get("title") or "").strip()
    short = script.get("format") == "short"  # short videos open on the joke: no stats box, title or chapter cards
    tracker = build_tracker(settings, title, beats, say) if title and not short else None
    say(f"Stats box: {tracker['label'] + ' (' + tracker['unit'] + ')' if tracker else 'none'}")
    elapsed = 0.0
    stated: dict[int, float] = {}
    announcements = {} if short else announce.plan(beats, title)
    game = scenery.is_game_video(title, [str(b.get("narration", "")) for b in beats if isinstance(b, dict)])
    say(f"Hotbar: {'on (video game topic)' if game else 'off'}")
    cast = build_cast(settings, beats, say)
    say(f"Cast: {len(cast)} characters, {sum(1 for c in cast.values() if c['voice'])} with voices")
    scenes: list[dict] = []
    last_overlay = -OVERLAY_GAP
    last_sfx = last_laugh = -99
    counts: dict[str, int] = {}
    previous: set[str] = set()
    previous_setting = ""
    run = 0
    for offset in range(0, len(beats), BATCH_SIZE):
        batch = beats[offset:offset + BATCH_SIZE]
        say(f"Directing beats {offset + 1}-{offset + len(batch)} of {len(beats)}")
        directed = _direct_batch(settings, batch, say, tracker)
        for beat, choice in zip(batch, directed):
            narration = str(beat.get("narration", ""))
            names = [_key(n) for n in beat.get("characters") or [] if isinstance(n, str) and _key(n) in cast]
            names = list(dict.fromkeys(names))[:6]
            chosen = {_key(c["name"]): c for c in choice.get("characters", [])
                      if isinstance(c, dict) and isinstance(c.get("name"), str)}
            xs = _layout(len(names))
            people = []
            for name, x in zip(names, xs):
                pick = chosen.get(name, {})
                people.append({
                    **{k: v for k, v in cast[name].items() if k != "voice"}, "name": name,
                    "x": round(x, 3),
                    "facing": ("right" if len(scenes) % 2 == 0 else "left") if len(names) == 1 else ("right" if x < 0.5 else "left"),
                    "pose": _pick(pick.get("pose"), POSES, scenery.guess_pose(narration) or "stand"),
                    "expression": _pick(pick.get("expression"), EXPRESSIONS, scenery.guess_expression(narration) or "neutral"),
                    "holding": _pick(pick.get("holding"), HOLDING, scenery.guess_holding(narration) if name == names[0] else None),
                    "label": name if name not in previous else None,
                })
            setting = _pick(choice.get("setting"), SETTINGS,
                            scenery.guess_setting(str(beat.get("setting", ""))) or scenery.guess_setting(narration) or "street")
            if setting == "office" and not scenery.office_fits(narration + " " + str(beat.get("setting", ""))):
                setting = scenery.guess_setting(narration) or scenery.vary("office", len(scenes))  # office is not a default
                if setting == "office":
                    setting = scenery.vary("office", len(scenes))
            used = counts.get(setting, 0)
            if len(beats) >= 8 and used >= max(3, len(beats) * MAX_SHARE):  # one place must not take over the video
                setting = scenery.vary(setting, len(scenes))
            counts[setting] = counts.get(setting, 0) + 1
            run = run + 1 if setting == previous_setting else 1
            if run > MAX_RUN:  # long stretch in one place: move to where the narration points, else a related place
                alt = scenery.guess_setting(narration)
                setting = alt if alt and alt != setting else scenery.vary(setting, len(scenes))
                run = 1
            if setting != previous_setting:  # a new place re-introduces everyone on screen
                for person in people:
                    person["label"] = person["label"] or _key(str(person.get("name", "")))
            previous, previous_setting = set(names), setting
            caption, highlight = _caption(str(beat.get("narration", "")), beat.get("emphasis") or [])
            scene = {
                "setting": setting,
                "time_of_day": _pick(choice.get("time_of_day"), ("day", "dusk", "night"), "day"),
                "characters": people, "caption": caption, "highlight": highlight,
            }
            scene["props"] = _props(choice.get("props"), narration, setting, len(scenes), [p["x"] for p in people])
            weather = _pick(choice.get("weather"), WEATHER, scenery.guess_weather(narration))
            if weather:
                scene["weather"] = weather
            hotbar = HotbarSpec.from_dict(choice.get("hotbar")) if game and choice.get("hotbar") else None
            if not game:
                pass  # never show a hotbar outside video-game videos
            elif hotbar:
                scene["hotbar"] = {"items": list(hotbar.items), "selected": hotbar.selected, "label": hotbar.label}
            elif "hotbar" not in choice:
                guessed = scenery.guess_hotbar(narration)
                if guessed:
                    scene["hotbar"] = guessed
            overlay = _overlay(choice.get("overlay"), narration)
            if "overlay" not in choice and not overlay:
                skip = scenery.guess_time_skip(narration)
                overlay = {"kind": "time", "text": skip} if skip else None
            quiet = announcements.get(len(scenes))  # title and chapter cards own the screen
            if overlay and not quiet and len(scenes) - last_overlay >= OVERLAY_GAP:
                scene["overlay"] = overlay
                last_overlay = len(scenes)
            effects = [x for x in (SfxSpec.from_dict(i) for i in (choice.get("sfx") if isinstance(choice.get("sfx"), list) else [])[:2]) if x]
            if effects and not quiet and len(scenes) - last_sfx >= SFX_GAP:
                if any(e.name in ("laugh", "rimshot") for e in effects) and len(scenes) - last_laugh < LAUGH_GAP:
                    effects = [e for e in effects if e.name not in ("laugh", "rimshot")]
                if effects:
                    scene["sfx"] = [{"name": e.name, "at": e.at} for e in effects]
                    last_sfx = len(scenes)
                    if any(e.name in ("laugh", "rimshot") for e in effects):
                        last_laugh = len(scenes)
            if "extras" in choice and choice["extras"] is None:
                extras = None
            else:
                extras = _pick(choice.get("extras"), EXTRAS, scenery.guess_extras(narration, setting, len(scenes)))
            if extras:
                scene["extras"] = extras
            spoken = announcements.get(len(scenes))
            if spoken and spoken.kind == "title":
                scene["title"] = spoken.heading
            elif spoken:
                scene["chapter"] = {"number": spoken.number, "heading": spoken.heading}
            if tracker and len(scenes) >= 1:
                value = choice.get("elapsed")
                if isinstance(value, (int, float)) and not isinstance(value, bool) and elapsed <= value < 1e6:
                    stated[len(scenes)] = float(value)  # never lets the clock run backwards
                    elapsed = float(value)
            counter = _valid_counter(choice.get("counter"), str(beat.get("narration", "")))
            if counter:
                scene["counter"] = counter
            scenes.append(scene)
    if tracker and stated:
        levels = _tracker_levels(len(scenes), stated)
        for i in range(1, len(scenes)):
            if levels[i] != levels[i - 1]:  # a box stuck on the same number tells the viewer nothing
                scenes[i]["tracker"] = {**tracker, "from": levels[i - 1], "to": levels[i]}
    return {"cast": [{**c, "name": n} for n, c in cast.items()], "scenes": scenes}
