import pytest

from whatif.render import anim, shots


def _plan(duration, caps=(), talks=(), chars=2):
    return shots.plan_shots(duration, list(caps), list(talks), chars)


@pytest.mark.parametrize("duration", [1.0, 2.5, 4.0, 6.9, 8.4, 15.0, 31.0])
def test_shots_tile_the_beat_without_gaps_or_tiny_pieces(duration):
    plan = _plan(duration)
    assert plan[0].start == 0 and plan[-1].end == pytest.approx(duration)
    assert all(a.end == b.start for a, b in zip(plan, plan[1:]))
    assert all(s.end - s.start >= shots.MIN_SHOT for s in plan) or len(plan) == 1
    assert plan[0].framing == shots.WIDE
    assert all((a.framing, a.target) != (b.framing, b.target) for a, b in zip(plan, plan[1:]))


def test_pace_is_a_cut_every_few_seconds():
    assert len(_plan(30.0)) >= 8


def test_cuts_snap_to_nearby_caption_starts():
    plan = _plan(6.0, caps=[0.0, 3.4])
    assert plan[1].start == pytest.approx(3.4)


def test_speaker_gets_the_shot():
    plan = _plan(9.0, talks=[(1, 3.2, 9.0)])
    assert any(s.target == 1 and s.framing in (shots.CLOSEUP, shots.MEDIUM) for s in plan[1:])


def test_no_characters_means_wide_only():
    assert {s.framing for s in _plan(12.0, chars=0)} == {shots.WIDE}


@pytest.mark.parametrize("framing", ["wide", "medium", "closeup", "feet"])
def test_camera_boxes_stay_on_canvas_and_keep_aspect(framing):
    for t in (0.0, 1.5, 3.0):
        left, top, right, bottom = anim.shot_box(framing, t, 3.0, 1, (1700.0, 918.0), 475.0, 1920, 1080)
        assert 0 <= left < right <= 1920 and 0 <= top < bottom <= 1080
        assert (right - left) / (bottom - top) == pytest.approx(1920 / 1080)


def test_closeup_is_tighter_than_medium_than_wide():
    width = lambda f: (lambda b: b[2] - b[0])(anim.shot_box(f, 1, 3, 0, (960.0, 918.0), 475.0, 1920, 1080))
    assert width("closeup") < width("medium") < width("wide")
