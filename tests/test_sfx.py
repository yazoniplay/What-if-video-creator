import wave
from types import SimpleNamespace as NS

from whatif.render import sfx
from whatif.render.spec import SceneSpec


def _plan(start, duration, **scene):
    return NS(start=start, duration=duration, scene=SceneSpec.from_dict(scene))


def test_cues_follow_the_scene():
    plans = [
        _plan(0.0, 8.0, setting="bedroom", props=[{"name": "alarm_clock"}]),
        _plan(8.0, 6.0, setting="office", title="What if?", tracker={"label": "Days", "from": 1, "to": 3}),
        _plan(14.0, 5.0, setting="office", chapter={"number": 2, "heading": "Day three"}, counter={"label": "X", "to": 5}),
    ]
    names = [n for _, n in sfx.events_for(plans)]
    assert names.count("whoosh") == 2 and names.count("title") == 1 and names.count("swoosh") == 1
    assert names.count("ding") == 2 and names.count("beep") > 5
    assert all(t >= 0 for t, _ in sfx.events_for(plans))


def test_every_sound_is_bounded_and_audible():
    for name, make in sfx.SOUNDS.items():
        samples = make(8000)
        assert samples and max(abs(v) for v in samples) > 0.05, name
        assert max(abs(v) for v in samples) < 2.5, name


def test_track_is_the_right_length_and_does_not_clip(tmp_path):
    cues = [(0.5, "whoosh"), (0.5, "ding"), (0.5, "pop"), (0.5, "title"), (9.9, "ding")]  # one runs past the end
    out = sfx.render_track(cues, 10.0, tmp_path / "s.wav", rate=8000)
    with wave.open(str(out)) as wav:
        assert wav.getnframes() == 80000 and wav.getnchannels() == 1 and wav.getsampwidth() == 2
        data = wav.readframes(wav.getnframes())
    assert max(abs(int.from_bytes(data[i:i + 2], "little", signed=True)) for i in range(0, len(data), 2)) <= 32767
    assert any(data)
