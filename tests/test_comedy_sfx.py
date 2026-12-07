import dataclasses
import json
import math
import wave

from whatif import direct, llm
from whatif.config import Settings
from whatif.render import sfx
from whatif.render.spec import SceneSpec, SfxSpec
from whatif.render.timeline import BeatPlan


def test_every_sound_is_finite_nonempty_and_levelled(tmp_path):
    for name, make in sfx.SOUNDS.items():
        samples = make(24000)
        assert samples and all(math.isfinite(v) for v in samples), name
    out = sfx.render_track([(0.1, n) for n in sfx.COMEDY], 4.0, tmp_path / "t.wav")
    with wave.open(str(out)) as w:
        assert w.getnframes() == 4 * 24000


def test_spec_and_cues():
    assert SfxSpec.from_dict("laugh") == SfxSpec("laugh", "end") and SfxSpec.from_dict({"name": "nope"}) is None
    scene = SceneSpec.from_dict({"sfx": [{"name": "rimshot", "at": "end"}, "gasp", "bogus"],
                                 "props": [{"name": "money"}], "characters": [{"name": "A", "pose": "jump"}]})
    assert [e.name for e in scene.sfx] == ["rimshot", "gasp"]
    cues = dict((n, t) for t, n in sfx.events_for([BeatPlan(0, 10.0, 6.0, scene)]))
    assert cues["rimshot"] == 10.0 + 5.75 and "cash" in cues and "boing" in cues


def test_props_do_not_make_noise_in_every_beat():
    scene = SceneSpec.from_dict({"props": [{"name": "duck"}]})
    plans = [BeatPlan(i, i * 2.0, 2.0, scene) for i in range(4)]
    assert sum(n == "quack" for _, n in sfx.events_for(plans)) == 2


def test_director_keeps_sound_effects_spaced(monkeypatch):
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    settings = Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})
    reply = json.dumps({"scenes": [{"sfx": [{"name": "laugh", "at": "end"}]} for _ in range(6)]})
    monkeypatch.setattr(llm, "run_model", lambda s, m: reply if "art director" in m[0].content else "nope")
    beats = [{"narration": f"Beat {i}.", "setting": "home", "characters": ["Sam"]} for i in range(6)]
    scenes = direct.direct_scenes(settings, {"title": "", "beats": beats, "format": "short"})["scenes"]
    shown = [i for i, s in enumerate(scenes) if "sfx" in s]
    assert shown and all(b - a >= direct.LAUGH_GAP for a, b in zip(shown, shown[1:]))
