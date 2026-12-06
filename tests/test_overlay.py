import dataclasses

from whatif import direct, llm
from whatif.config import Settings
from whatif.render import hud, scenery
from whatif.render.spec import OverlaySpec, SceneSpec


def test_overlay_spec_validates():
    assert OverlaySpec.from_dict({"kind": "time", "text": "Three days later"}).text == "Three days later"
    assert OverlaySpec.from_dict({"kind": "joke", "text": "x"}) is None and OverlaySpec.from_dict({"kind": "fact", "text": " "}) is None
    assert SceneSpec.from_dict({"overlay": {"kind": "place", "text": "Tokyo"}}).overlay.kind == "place"


def test_overlay_drops_in_holds_and_leaves():
    o = OverlaySpec("fact", "Whales sleep with half a brain")
    assert hud.overlay_svg(o, 0.1, 6) == "" and hud.overlay_svg(o, 5.9, 6) == ""
    assert "Whales" in hud.overlay_svg(o, 1.5, 6)
    assert "GOOD TO KNOW" in hud.overlay_svg(o, 1.5, 6) and "GOOD TO KNOW" not in hud.overlay_svg(OverlaySpec("time", "A week later"), 1.5, 6)


def test_time_skip_phrases_found():
    assert scenery.guess_time_skip("Three days later, the milk is gone.") == "Three days later"
    assert scenery.guess_time_skip("By day four you are cranky.") == "By day four"
    assert scenery.guess_time_skip("You eat toast.") is None


def _settings():
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    return Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})


def test_director_keeps_overlays_rare_and_honest(monkeypatch):
    monkeypatch.setattr(llm, "run_model", lambda s, m: "nope")
    beats = [{"narration": f"Two days later, beat {i}.", "setting": "home", "characters": ["Sam"]} for i in range(8)]
    scenes = direct.direct_scenes(_settings(), {"title": "", "beats": beats})["scenes"]
    shown = [i for i, s in enumerate(scenes) if "overlay" in s]
    assert shown and all(b - a >= direct.OVERLAY_GAP for a, b in zip(shown, shown[1:]))


def test_invented_stat_is_rejected():
    assert direct._overlay({"kind": "stat", "text": "9 billion people"}, "About 8 billion people live here.") is None
    assert direct._overlay({"kind": "stat", "text": "8 billion people"}, "About 8 billion people live here.")
