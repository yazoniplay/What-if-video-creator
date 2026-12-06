import dataclasses

from whatif import direct, llm
from whatif.config import Settings
from whatif.render import hud
from whatif.render.spec import HOTBAR_ITEMS, HotbarSpec, SceneSpec


def test_hotbar_spec_keeps_known_items_and_clamps():
    spec = HotbarSpec.from_dict({"items": ["sword", "banana", "grass"] + ["torch"] * 9, "selected": 99, "label": "Creative mode"})
    assert spec.items[:2] == ("sword", "grass") or spec.items[0] == "sword"
    assert len(spec.items) <= 9 and spec.selected == 8 and spec.label == "Creative mode"
    assert HotbarSpec.from_dict({"items": ["banana"]}) is None and HotbarSpec.from_dict("x") is None
    assert SceneSpec.from_dict({"hotbar": ["pickaxe", "stone"]}).hotbar.items == ("pickaxe", "stone")


def test_every_hotbar_item_has_a_square_icon():
    for name in HOTBAR_ITEMS:
        rows = hud._ICONS[name]
        assert len(rows) == 12 and all(len(r) == 12 for r in rows) and set("".join(rows)) <= set(hud._PALETTE) | {"."}


def test_hotbar_draws_slots_and_pops_items_in():
    spec = HotbarSpec(("sword", "grass", None), 1)
    early, late = hud.hotbar_svg(spec, 0.0), hud.hotbar_svg(spec, 3.0)
    assert late.count("<rect") > early.count("<rect") and "#ffffff" in late


def test_director_shows_a_hotbar_for_game_narration(monkeypatch):
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    settings = Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})
    monkeypatch.setattr(llm, "run_model", lambda s, m: "nope")
    script = {"title": "What if you had creative mode in real life?", "beats": [
        {"narration": "You open your inventory and grab a pickaxe.", "setting": "park", "characters": ["Sam"]},
        {"narration": "Sam eats lunch.", "setting": "kitchen", "characters": ["Sam"]}]}
    scenes = direct.direct_scenes(settings, script)["scenes"]
    assert scenes[0]["hotbar"]["items"] and "hotbar" not in scenes[1]



def test_no_hotbar_on_ordinary_videos_even_if_the_ai_asks(monkeypatch):
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    settings = Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})
    reply = '{"scenes": [{"setting": "store", "hotbar": {"items": ["sword"]}}]}'
    monkeypatch.setattr(llm, "run_model", lambda s, m: reply if "art director" in m[0].content else "nope")
    script = {"title": "What if you never slept?", "beats": [
        {"narration": "Check your inventory of city blocks and crafting skills.", "setting": "store", "characters": ["Sam"]}]}
    assert "hotbar" not in direct.direct_scenes(settings, script)["scenes"][0]
