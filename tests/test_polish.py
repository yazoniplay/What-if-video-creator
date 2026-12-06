from whatif.render import hud, shots
from whatif.render.spec import TrackerSpec


def test_second_unit_only_when_it_reads_naturally():
    t = TrackerSpec("HOURS", "hours", 0, 18)
    assert "days" not in hud.tracker_svg(t, 9.0)          # 0.75 days says nothing
    assert "days" in hud.tracker_svg(TrackerSpec("HOURS", "hours", 48, 72), 9.0)
    one = hud.tracker_svg(TrackerSpec("HOURS", "hours", 24, 24), 9.0)
    assert ">day<" in one and ">days<" not in one          # "1 day", not "1 days"


def test_speakers_are_mostly_covered_in_medium_shots():
    plan = shots.plan_shots(30.0, [i * 2.0 for i in range(1, 15)], [(0, 0.0, 30.0)], 2)
    framings = [s.framing for s in plan[1:]]
    assert framings.count(shots.MEDIUM) > framings.count(shots.CLOSEUP)
