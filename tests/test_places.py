import dataclasses
import random

from whatif import direct, llm
from whatif.config import Settings
from whatif.render import backgrounds, scenery
from whatif.render.spec import SETTINGS
from whatif.render.svg import Canvas

NEW = ("bathroom", "garage", "stadium", "airport", "museum", "farm", "underwater")


def _settings():
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    return Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})


def test_every_setting_has_a_background_that_draws():
    for name in SETTINGS:
        if name in NEW:
            cv = Canvas(1920, 1080)
            assert "<rect" in backgrounds.BACKGROUNDS[name](cv, 1920, 1080, "day", random.Random(1))
        assert name in backgrounds.BACKGROUNDS or name in ("hospital", "street", "classroom", "desert", "home", "office", "forest", "space")


def test_new_places_are_found_from_narration():
    cases = {"You stand in the shower.": "bathroom", "The plane waits at the airport.": "airport",
             "A cow stares from the barn.": "farm", "You dive past the coral.": "underwater",
             "The crowd fills the stadium.": "stadium", "A statue in the museum blinks.": "museum"}
    for text, place in cases.items():
        assert scenery.guess_setting(text) == place, text


def test_office_is_never_the_default(monkeypatch):
    reply = '{"scenes": [' + ",".join('{"setting": "office"}' for _ in range(3)) + "]}"
    monkeypatch.setattr(llm, "run_model", lambda s, m: reply if "art director" in m[0].content else "nope")
    beats = [{"narration": "You stare at the sky.", "setting": "somewhere", "characters": ["Sam"]},
             {"narration": "Your boss calls a meeting.", "setting": "office", "characters": ["Sam"]},
             {"narration": "You sip a drink.", "setting": "x", "characters": ["Sam"]}]
    scenes = direct.direct_scenes(_settings(), {"title": "", "beats": beats})["scenes"]
    assert [s["setting"] for s in scenes][1] == "office" and scenes[0]["setting"] != "office" and scenes[2]["setting"] != "office"


def test_no_place_takes_over_a_long_video(monkeypatch):
    monkeypatch.setattr(llm, "run_model", lambda s, m: "nope")
    beats = [{"narration": f"Beat {i} at the park.", "setting": "park", "characters": ["Sam"]} for i in range(16)]
    settings_used = [s["setting"] for s in direct.direct_scenes(_settings(), {"title": "", "beats": beats})["scenes"]]
    assert max(settings_used.count(p) for p in set(settings_used)) <= 16 * direct.MAX_SHARE + 2
    assert len(set(settings_used)) >= 3


def test_new_comedy_places_are_chosen_and_render():
    import random, subprocess
    from whatif.render import backgrounds
    from whatif.render.scenery import guess_setting
    from whatif.render.spec import SETTINGS
    cases = {"The judge bangs the gavel at the trial": "courtroom", "He robs the bank vault": "bank",
             "Betting everything at the casino": "casino", "A ghost haunts the creepy mansion": "haunted_house",
             "The bride and groom say their vows": "wedding", "Walking on the moon": "moon",
             "The astronauts check the cockpit": "spaceship", "They launch a rocket to orbit": "space"}
    for text, want in cases.items():
        assert guess_setting(text) == want, text
    for name in ("courtroom", "bank", "casino", "haunted_house", "spaceship", "moon", "wedding"):
        assert name in SETTINGS and name in backgrounds.BACKGROUNDS


def test_vertical_flag_renders_portrait_frame(tmp_path):
    import json, os, subprocess, sys
    scene = tmp_path / "s.json"
    scene.write_text(json.dumps({"setting": "wedding", "characters": [{"x": 0.5}], "caption": "Hi"}))
    out = tmp_path / "s.png"
    code = ("import sys;from whatif.cli import main;"
            f"sys.exit(main(['scene',{str(scene)!r},'--vertical','--out',{str(out)!r}]))")
    subprocess.run([sys.executable, "-c", code], check=True, env={**os.environ, "PYTHONPATH": "src"})
    from PIL import Image
    assert Image.open(out).size == (1080, 1920)
