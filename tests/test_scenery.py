"""Settings, props, extras and actions follow the narration; the renderer draws them."""

import shutil

import pytest

from whatif.render import anim, animate, extras, props, scenery, shots
from whatif.render.spec import ACTIONS, SceneSpec
from whatif.render.timeline import BeatPlan


def test_birthday_gets_a_cake_not_a_street():
    text = "She blew out the candles on her birthday cake."
    setting = scenery.guess_setting(text)
    assert setting == "home"
    assert scenery.guess_props(text, setting)[0]["name"] == "cake"
    assert scenery.guess_extras(text, setting) == "family"


@pytest.mark.parametrize("text,setting", [
    ("The students filed into the classroom.", "classroom"),
    ("Breakfast in the kitchen.", "kitchen"),
    ("At recess the kids ran to the playground.", "playground"),
    ("Waves rolled over the beach.", "beach"),
    ("They ordered at the restaurant.", "restaurant"),
])
def test_setting_keywords(text, setting):
    assert scenery.guess_setting(text) == setting


def test_actions_follow_narration():
    assert scenery.guess_pose("The crowd began to clap.") == "clap"
    assert scenery.guess_pose("He started to dance") == "dance"
    assert scenery.guess_pose("Nothing special here") is None


def test_props_are_capped_and_valid():
    found = scenery.guess_props("a birthday party with balloons, gifts, a trophy, a tv and a car", "home")
    assert len(found) <= scenery.MAX_AUTO_PROPS and all(p["name"] in props.PROPS for p in found)


def test_every_prop_draws_over_time():
    for name in props.PROPS:
        assert props.draw_prop(name, 900, 900, 1.0, 0.0).startswith("<g")
        assert props.draw_prop(name, 900, 900, 1.0, 1.3)


def test_unknown_props_and_extras_fall_back():
    spec = SceneSpec.from_dict({"setting": "home", "extras": "aliens",
                                "props": [{"name": "nope"}, {"name": "cake", "x": 0.2}]})
    assert spec.extras is None and [p.name for p in spec.props] == ["cake"]


@pytest.mark.parametrize("pose", ACTIONS)
def test_every_action_animates(pose):
    states = [anim.character_anim(pose=pose, scale=1.0, x_fraction=0.5, width=1920, t=t, entrance=None,
                                  talking=False, seed=3) for t in (1.0, 1.2, 1.4)]
    assert all(len(s.arm_r) == 4 for s in states)
    assert len({(s.arm_r, s.bob, s.dx) for s in states}) > 1  # it actually moves


def test_extras_are_reproducible_and_move():
    scene = SceneSpec.from_dict({"setting": "street", "extras": "passersby"})
    a, b = extras.make_extras(scene, 7), extras.make_extras(scene, 7)
    assert [e.spec for e in a] == [e.spec for e in b] and a
    walker = a[0]
    assert walker.state(1.0, 1920).dx != walker.state(2.0, 1920).dx
    assert walker.state(1.0, 1920).walk is not None


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="rsvg-convert missing")
def test_scene_with_props_and_crowd_renders_a_frame():
    scene = SceneSpec.from_dict({
        "setting": "classroom", "extras": "students", "props": [{"name": "bookshelf", "x": 0.9}],
        "characters": [{"name": "T", "pose": "raise_hand", "seated": True, "x": 0.5}]})
    plan = BeatPlan(0, 0.0, 4.0, scene, shots=shots.plan_shots(4.0, [], [], 1))
    assert len(animate.BeatAnimator(plan, 7).frame(1.0)) == 1920 * 1080 * 3


def test_birthday_is_not_a_baby():
    from whatif.render.video import scene_for_beat
    scene = scene_for_beat({"narration": "Happy birthday to Mia", "characters": ["Mia"]}, 0)
    assert scene.characters[0].holding is None


def test_props_must_fit_the_setting():
    text = "Cutting sleep drives higher body mass"
    assert not any(p["name"] in ("bed", "car") for p in scenery.guess_props(text, "office"))
    assert scenery.guess_props("She went to sleep", "bedroom")[0]["name"] == "bed"


def test_props_avoid_the_cast_and_alternate_sides():
    left = scenery.guess_props("a trophy", "office", index=0, clear_of=[0.5])[0]["x"]
    right = scenery.guess_props("a trophy", "office", index=1, clear_of=[0.5])[0]["x"]
    assert left != right
    crowded = scenery.guess_props("a trophy", "office", index=0, clear_of=[0.12, 0.3])[0]["x"]
    assert abs(crowded - 0.12) > 0.13 and abs(crowded - 0.3) > 0.13


def test_most_beats_get_background_people_but_not_all():
    kinds = [scenery.guess_extras("Some narration.", "office", i) for i in range(6)]
    assert kinds.count("coworkers") == 4 and kinds.count(None) == 2
    assert scenery.guess_extras("Some narration.", "bedroom", 0) is None


def test_coworkers_sit_at_desks():
    scene = SceneSpec.from_dict({"setting": "office", "extras": "coworkers"})
    people = extras.make_extras(scene, 7)
    assert people and all(p.spec.seated for p in people)


def test_clock_props_follow_the_narration_and_fit_the_room():
    props_ = scenery.guess_props("The alarm clock rings and he reaches for coffee", "bedroom")
    names = [p["name"] for p in props_]
    assert "alarm_clock" in names and "coffee" not in names  # no coffee table in a bedroom
    assert [p["name"] for p in scenery.guess_props("a coffee break", "office")][0] == "coffee"


def test_held_items_follow_the_narration():
    assert scenery.guess_holding("She sips her coffee") == "mug"
    assert scenery.guess_holding("He keeps scrolling through notifications") == "phone"
    assert scenery.guess_holding("Nothing here") is None


def test_clock_props_animate():
    for name in ("alarm_clock", "wall_clock", "hourglass", "calendar", "coffee", "lightbulb"):
        assert props.draw_prop(name, 900, 900, 1.0, 0.5) != props.draw_prop(name, 900, 900, 1.0, 2.7)


def test_named_things_become_props():
    from whatif.render import scenery
    from whatif.render.props import PROPS
    cases = {"A clown emerges from the balloons.": "clown", "The duck watches the march.": "duck",
             "You have a million dollars.": "money", "The dog barks all night.": "dog", "A robot waves.": "robot"}
    for text, name in cases.items():
        assert name in [p["name"] for p in scenery.guess_props(text, "street", 0)], text
    assert all(n in PROPS for n, _ in scenery.PROP_RULES)
    assert "bus" not in [p["name"] for p in scenery.guess_props("A busy city.", "street", 0)]


def test_model_props_are_topped_up_with_things_the_narration_names():
    from whatif import direct
    names = [p["name"] for p in direct._props([{"name": "balloons"}], "A clown pops them while the duck watches.", "home", 0)]
    assert names[0] == "balloons" and "clown" in names and "duck" in names


def test_comedy_props_are_found_drawn_and_sound_right():
    from whatif.render import scenery, sfx
    from whatif.render.props import PROPS, draw_prop
    cases = {"He slips on a banana peel.": "banana_peel", "An anvil lands.": "anvil", "The piano plays itself.": "piano",
             "A ghost drifts by.": "ghost", "The bomb ticks.": "bomb", "An alien waves.": "ufo", "Ice cream melts.": "ice_cream"}
    for text, name in cases.items():
        place = "home" if name == "ghost" else "street"  # a ghost haunts indoors
        assert name in [p["name"] for p in scenery.guess_props(text, place, 0)], text
    for name, _ in scenery.PROP_RULES:
        assert name in PROPS and draw_prop(name, 900, 800, 1.0, 1.0)
    assert all(sound in sfx.SOUNDS for sound, _ in sfx.PROP_SOUNDS.values())
    assert "toilet" not in [p["name"] for p in scenery.guess_props("A toilet appears.", "arctic", 0)]
