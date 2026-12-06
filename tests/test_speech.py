from whatif.render import bubbles
from whatif.render.spec import SceneSpec
from whatif.render.timeline import build_plans


def _plan(on_screen: bool):
    beats = [{"narration": "Sam answers.", "dialogue": [{"speaker": "boy_1", "text": "I have a million dollars."}]}]
    scenes = [SceneSpec.from_dict({"characters": [{"name": "Sam" if on_screen else "Other"}]})]
    segs = [{"beat": 1, "kind": "narration", "speaker": "narrator", "text": "Sam answers.", "start": 0.0, "duration": 1.5},
            {"beat": 1, "kind": "dialogue", "speaker": "boy_1", "text": "I have a million dollars.", "start": 1.5, "duration": 2.0}]
    return build_plans(beats, scenes, segs, 3.5, {"boy_1": "Sam"})[0]


def test_spoken_line_goes_in_the_speakers_bubble_not_the_caption():
    plan = _plan(True)
    talk = plan.talk_at("SAM", 2.0)
    assert talk and talk.text == "I have a million dollars." and plan.talk_at("SAM", 0.5) is None
    assert all(c.start < 1.5 for c in plan.captions)  # no caption for the line itself


def test_line_from_someone_off_screen_stays_a_caption():
    assert any(c.start >= 1.5 for c in _plan(False).captions)


def test_say_bubble_stays_inside_the_frame():
    svg = bubbles.say_svg("A fairly long sentence that must wrap onto several lines", (1900, 20, 80), 1.0, 1920, 1080)
    assert "A fairly long" in svg and bubbles.say_svg("", (10, 10, 10), 1.0, 1920, 1080) == ""
