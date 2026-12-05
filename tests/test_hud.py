import dataclasses
import json
import shutil

import pytest

from whatif import direct
from whatif.render import hud
from whatif.render.spec import SceneSpec, TrackerSpec
from whatif import llm
from whatif.config import Settings

SCRIPT = {"beats": [
    {"narration": "Your mother goes into labour tonight.", "setting": "delivery room", "characters": ["Mother", "Father"]},
    {"narration": "By day three the street outside is quiet.", "setting": "city street", "characters": ["Father"]}]}


def _settings():
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    return Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})


def _model(monkeypatch, replies):
    queue = iter(replies)
    monkeypatch.setattr(llm, "run_model", lambda settings, messages: next(queue))


def test_title_pops_in_holds_and_leaves():
    assert hud.title_svg("What if you never slept?", -0.1) == ""
    assert "What if you never" in hud.title_svg("What if you never slept?", 1.0)
    assert hud.title_svg("x", hud.TITLE_LENGTH + 0.1) == ""
    assert max(len(line) for line in hud.title_lines("What If You Were Born Without a Father Today?")) <= hud.TITLE_WRAP


def test_tracker_rolls_up_and_calculates_the_second_unit():
    tracker = TrackerSpec("DAYS WITHOUT SLEEP", "days", 2, 3)
    assert hud.tracker_value(tracker, 0.0) == 2 and hud.tracker_value(tracker, 9.0) == 3
    svg = hud.tracker_svg(tracker, 9.0)
    assert "DAYS WITHOUT SLEEP" in svg and ">3<" in svg and ">72<" in svg and "hours" in svg  # 3 days = 72 hours


def test_tracker_spec_rejects_nonsense():
    assert TrackerSpec.from_dict({"label": "X", "from": 5, "to": 2}) is None
    assert TrackerSpec.from_dict({"label": "", "to": 2}) is None
    assert SceneSpec.from_dict({"tracker": {"label": "Days awake", "to": 3}}).tracker.label == "DAYS AWAKE"


def _directed(monkeypatch, tracker, elapsed):
    cast = {"cast": [{"name": "Mother", "outfit": "#451f3e", "hair": "long", "voice": "girl_1"},
                     {"name": "Father", "outfit": "#40562f", "hair": "short", "voice": "boy_1"}]}
    scenes = {"scenes": [{"setting": "hospital", "elapsed": elapsed[0]}, {"setting": "street", "elapsed": elapsed[1]}]}
    script = {**SCRIPT, "title": "What If You Never Slept Again?"}
    _model(monkeypatch, [json.dumps({"tracker": tracker}), json.dumps(cast), json.dumps(scenes)])
    return direct.direct_scenes(_settings(), script)["scenes"]


def test_title_goes_on_the_beat_after_the_intro(monkeypatch):
    first, second = _directed(monkeypatch, None, [None, None])
    assert "title" not in first and second["title"] == "What If You Never Slept Again?"


def test_tracker_follows_stated_time_and_never_goes_backwards(monkeypatch):
    tracker = {"label": "Days without sleep", "unit": "days"}
    first, second = _directed(monkeypatch, tracker, [1, 3])
    assert "tracker" not in first  # the intro has no stats box
    assert second["tracker"] == {"label": "DAYS WITHOUT SLEEP", "unit": "days", "from": 0.0, "to": 3.0}


def test_tracker_is_dropped_when_no_time_is_ever_stated(monkeypatch):
    scenes = _directed(monkeypatch, {"label": "Days", "unit": "days"}, [None, None])
    assert all("tracker" not in s for s in scenes)


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="rsvg-convert missing")
def test_frame_with_title_and_tracker_renders():
    from whatif.render import animate, shots
    from whatif.render.timeline import BeatPlan
    scene = SceneSpec.from_dict({"setting": "bedroom", "title": "What if you never slept?",
                                 "tracker": {"label": "Days awake", "unit": "days", "from": 1, "to": 3},
                                 "characters": [{"name": "A", "x": 0.5}]})
    plan = BeatPlan(0, 0.0, 6.0, scene, shots=shots.plan_shots(6.0, [], [], 1))
    assert len(animate.BeatAnimator(plan, 7).frame(1.0)) == 1920 * 1080 * 3
