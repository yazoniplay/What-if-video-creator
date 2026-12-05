import dataclasses
import importlib
import json
import sys
import types
from types import SimpleNamespace

from whatif import announce, direct
from whatif.config import Settings
from whatif.render import hud, timeline
from whatif.render.spec import SceneSpec, TrackerSpec

BEATS = [{"narration": "Intro.", "chapter": "The setup"}, {"narration": "Two."}, {"narration": "Three."},
         {"narration": "Four.", "chapter": "Day three"}, {"narration": "Five.", "chapter": "A week on"}]


def test_title_goes_after_the_intro_and_chapters_after_the_first_are_spoken():
    found = announce.plan(BEATS, "What If You Never Slept Again?")
    assert found[1].kind == "title" and found[1].text == "What If You Never Slept Again?"
    assert found[3].text == "Chapter two. Day three" and found[3].number == 2
    assert found[4].text == "Chapter three. A week on"
    assert 0 not in found  # chapter 1 opens the video; it has the title card instead


def test_chapter_on_the_title_beat_yields_to_the_title():
    found = announce.plan([{"narration": "a", "chapter": "One"}, {"narration": "b", "chapter": "Two"}], "T")
    assert found[1].kind == "title" and len(found) == 1


def test_no_title_means_no_title_announcement():
    assert all(a.kind == "chapter" for a in announce.plan(BEATS, "").values())


def _voice(monkeypatch):
    class Tts:
        def generate_sse(self, **kwargs):
            yield SimpleNamespace(type="chunk", audio=b"\x00" * 48000)

    monkeypatch.setitem(sys.modules, "cartesia", types.SimpleNamespace(Cartesia=lambda api_key: SimpleNamespace(tts=Tts())))
    sys.modules.pop("whatif.voice", None)
    return importlib.import_module("whatif.voice")


def _settings():
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    return Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})


def test_the_narrator_speaks_the_title_and_chapter_headings(monkeypatch, tmp_path):
    voice = _voice(monkeypatch)
    script = tmp_path / "s.json"
    script.write_text(json.dumps({"title": "What If You Never Slept?", "beats": BEATS}))
    segs = voice.load_segments(script, _settings())
    spoken = [(s["beat"], s["text"]) for s in segs if s["kind"] == "announcement"]
    assert spoken == [(2, "What If You Never Slept?"), (4, "Chapter two. Day three"), (5, "Chapter three. A week on")]
    order = [s["kind"] for s in segs if s["beat"] == 2]
    assert order == ["announcement", "narration"]  # read first, then the beat's own narration


def test_announcement_sets_card_length_and_has_no_caption():
    segs = [{"beat": 1, "kind": "narration", "speaker": "narrator", "text": "Intro", "start": 0.0, "duration": 2.0,
             "word_timestamps": [{"words": ["Intro"], "start": [0.0], "end": [0.5]}]},
            {"beat": 2, "kind": "announcement", "speaker": "narrator", "text": "What if", "start": 2.0, "duration": 2.5,
             "word_timestamps": [{"words": ["What", "if"], "start": [0.0, 0.3], "end": [0.3, 0.6]}]},
            {"beat": 2, "kind": "narration", "speaker": "narrator", "text": "Two words", "start": 4.5, "duration": 3.0,
             "word_timestamps": [{"words": ["Two", "words"], "start": [0.0, 0.5], "end": [0.5, 1.0]}]}]
    beats = [{"narration": "Intro"}, {"narration": "Two words"}]
    scenes = [SceneSpec(), SceneSpec(title="What if")]
    plans = timeline.build_plans(beats, scenes, segs, 7.5)
    assert plans[1].announce == 2.5 and plans[0].announce is None
    assert all("What" not in c.text for c in plans[1].captions)


def test_clock_ramps_through_beats_that_state_no_time():
    levels = direct._tracker_levels(6, {2: 1.0, 5: 4.0})
    assert levels == [0.0, 0.5, 1.0, 2.0, 3.0, 4.0]
    assert direct._tracker_levels(4, {1: 2.0}) == [0.0, 2.0, 2.0, 2.0]  # holds after the last stated time


def test_tracker_rolls_across_the_whole_beat():
    tracker = TrackerSpec("DAYS", "days", 0, 6)
    mid = hud.tracker_value(tracker, 5.0, beat_length=10.0)
    assert 0 < mid < 6 and hud.tracker_value(tracker, 9.9, beat_length=10.0) == 6
    assert hud.tracker_value(tracker, 5.0, beat_length=10.0) < hud.tracker_value(tracker, 7.0, beat_length=10.0)
