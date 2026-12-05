import shutil

import pytest

from whatif.render import bubbles, scenery
from whatif.render.spec import EXPRESSIONS, SceneSpec


def test_new_expressions_are_accepted_and_unknown_ones_fall_back():
    assert {"tired", "sad"} <= set(EXPRESSIONS)
    assert SceneSpec.from_dict({"characters": [{"expression": "tired"}]}).characters[0].expression == "tired"
    assert SceneSpec.from_dict({"characters": [{"expression": "sparkly"}]}).characters[0].expression == "neutral"


def test_expression_follows_the_narration():
    assert scenery.guess_expression("After three days he is exhausted") == "tired"
    assert scenery.guess_expression("She was crying alone") == "sad"
    assert scenery.guess_expression("A normal morning") is None


def test_bubbles_match_pose_and_mood():
    assert bubbles.bubble_for("think", "neutral") == ("thought", "?")
    assert bubbles.bubble_for("stand", "tired") == ("z", "Z")
    assert bubbles.bubble_for("stand", "neutral") is None


def test_bubble_pops_in_after_a_beat():
    assert bubbles.bubble_svg("speech", "HA HA", 500, 300, 50, 0.2, True) == ""
    assert "HA HA" in bubbles.bubble_svg("speech", "HA HA", 500, 300, 50, 1.5, True)
    assert "Z" in bubbles.bubble_svg("z", "Z", 500, 300, 50, 1.5, False)


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="rsvg-convert missing")
@pytest.mark.parametrize("expression", EXPRESSIONS)
def test_every_expression_draws(expression):
    from whatif.render import animate, shots
    from whatif.render.timeline import BeatPlan
    scene = SceneSpec.from_dict({"setting": "bedroom", "characters": [{"name": "A", "expression": expression, "pose": "think"}]})
    plan = BeatPlan(0, 0.0, 4.0, scene, present_before=frozenset({"A"}), shots=shots.plan_shots(4.0, [], [], 1))
    assert len(animate.BeatAnimator(plan, 7).frame(1.5)) == 1920 * 1080 * 3
