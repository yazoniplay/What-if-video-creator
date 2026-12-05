import dataclasses
import importlib
import json
import sys
import types
from types import SimpleNamespace

from whatif.config import Settings


def _fake_cartesia(monkeypatch, sizes):
    calls = iter(sizes)

    class Tts:
        def generate_sse(self, **kwargs):
            n = next(calls)
            yield SimpleNamespace(type="chunk", audio=b"\x00" * n)
            yield SimpleNamespace(type="timestamps", word_timestamps={"words": ["a"], "start": [0.0], "end": [0.1]})

    class Cartesia:
        def __init__(self, api_key):
            self.tts = Tts()

    monkeypatch.setitem(sys.modules, "cartesia", types.SimpleNamespace(Cartesia=Cartesia))
    sys.modules.pop("whatif.voice", None)


def test_segments_carry_start_and_duration(tmp_path, monkeypatch):
    _fake_cartesia(monkeypatch, [88200, 44100, 176400])  # 1.0 s, 0.5 s, 2.0 s
    voice = importlib.import_module("whatif.voice")  # fresh import, so it binds this test's fake Cartesia

    script = tmp_path / "script.json"
    script.write_text(json.dumps({"beats": [
        {"narration": "Hello there.", "dialogue": [{"speaker": "girl_1", "text": "Hi!"}]},
        {"narration": "Second beat."},
    ]}))
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    base.update(groq_api_key="g", cartesia_api_key="c", girl_voice_ids=("v1", "v2", "v3"), boy_voice_ids=("b1", "b2"))
    settings = Settings(**base)
    out = tmp_path / "n.wav"
    voice.generate_voice(settings, script, out)
    segs = json.loads(out.with_suffix(".timestamps.json").read_text())["segments"]
    assert [(s["start"], s["duration"]) for s in segs] == [(0.0, 1.0), (1.0, 0.5), (1.5, 2.0)]
