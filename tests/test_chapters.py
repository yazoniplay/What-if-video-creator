import dataclasses
import re

from whatif import direct, llm
from whatif.config import Settings
from whatif.render import hud
from whatif.render.spec import SceneSpec
from whatif.script import Beat


def _shift(svg: str) -> float:
    return float(re.search(r'translate\((-?[\d.]+) 0\)', svg).group(1))


def test_chapter_card_slides_in_holds_and_leaves():
    assert hud.chapter_svg(2, "The first week", -0.1) == "" and hud.chapter_svg(2, "x", hud.CHAPTER_LENGTH) == ""
    mid = hud.chapter_svg(2, "The first week", 1.2)
    assert "CHAPTER 2" in mid and "The first week" in mid and _shift(mid) == 0
    assert _shift(hud.chapter_svg(2, "The first week", 0.05)) < -500  # still sliding in


def test_scene_spec_reads_and_rejects_chapters():
    assert SceneSpec.from_dict({"chapter": {"number": 3, "heading": "Day three"}}).chapter.number == 3
    assert SceneSpec.from_dict({"chapter": {"number": 3}}).chapter is None


def test_beat_carries_an_optional_chapter():
    assert Beat("n", [], "s", []).chapter is None
    assert dataclasses.asdict(Beat("n", [], "s", [], chapter="Day one"))["chapter"] == "Day one"


def test_director_adds_cards_for_later_chapters_only(monkeypatch):
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    settings = Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})
    monkeypatch.setattr(llm, "run_model", lambda s, m: "nope")
    script = {"title": "", "beats": [
        {"narration": "A.", "setting": "kitchen", "characters": ["Mom"], "chapter": "The start"},
        {"narration": "B.", "setting": "kitchen", "characters": ["Mom"]},
        {"narration": "C.", "setting": "kitchen", "characters": ["Mom"], "chapter": "Day three"}]}
    scenes = direct.direct_scenes(settings, script)["scenes"]
    assert "chapter" not in scenes[0] and "chapter" not in scenes[1]
    assert scenes[2]["chapter"] == {"number": 2, "heading": "Day three"}
