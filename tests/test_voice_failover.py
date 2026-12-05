import dataclasses
import importlib
import json
import sys
import types
from types import SimpleNamespace

import pytest

from whatif.config import Settings


def _setup(monkeypatch, tmp_path, dead_keys, keys):
    used: list[str] = []

    class Tts:
        def __init__(self, key):
            self.key = key

        def generate_sse(self, **kwargs):
            used.append(self.key)
            if self.key in dead_keys:
                raise RuntimeError(f"{self.key} is out of credit")
            yield SimpleNamespace(type="chunk", audio=b"\x00" * 4800)

    class Cartesia:
        def __init__(self, api_key):
            self.tts = Tts(api_key)

    monkeypatch.setitem(sys.modules, "cartesia", types.SimpleNamespace(Cartesia=Cartesia))
    sys.modules.pop("whatif.voice", None)
    voice = importlib.import_module("whatif.voice")  # fresh import, so it binds this test's fake Cartesia

    script = tmp_path / "script.json"
    script.write_text(json.dumps({"beats": [{"narration": "One."}, {"narration": "Two."}, {"narration": "Three."}]}))
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    base.update(groq_api_key="g", girl_voice_ids=("v1", "v2", "v3"), boy_voice_ids=("b1", "b2"), **keys)
    return voice, Settings(**base), script, used


def test_keys_are_tried_in_order_and_unset_ones_skipped():
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    s = Settings(**{**base, "cartesia_api_key": "a", "cartesia_api_key_tertiary": "c"})
    assert s.cartesia_keys == (("primary", "a"), ("tertiary", "c"))


def test_falls_through_to_the_third_key_and_stays_on_it(monkeypatch, tmp_path):
    voice, settings, script, used = _setup(
        monkeypatch, tmp_path, {"k1", "k2"},
        dict(cartesia_api_key="k1", cartesia_api_key_secondary="k2", cartesia_api_key_tertiary="k3"))
    logs: list[str] = []
    voice.generate_voice(settings, script, tmp_path / "n.wav", log=logs.append)
    assert used == ["k1", "k2", "k3", "k3", "k3"]  # first beat walks the chain; later beats go straight to k3
    assert any("switching to tertiary" in m for m in logs)


def test_reports_every_failure_when_all_keys_are_dead(monkeypatch, tmp_path):
    voice, settings, script, _ = _setup(
        monkeypatch, tmp_path, {"k1", "k2", "k3"},
        dict(cartesia_api_key="k1", cartesia_api_key_secondary="k2", cartesia_api_key_tertiary="k3"))
    with pytest.raises(voice.VoiceError) as error:
        voice.generate_voice(settings, script, tmp_path / "n.wav")
    text = str(error.value)
    assert "all 3 keys" in text and "primary: k1" in text and "tertiary: k3" in text


def test_a_single_key_still_works_and_fails_clearly(monkeypatch, tmp_path):
    voice, settings, script, _ = _setup(monkeypatch, tmp_path, {"k1"}, dict(cartesia_api_key="k1"))
    with pytest.raises(voice.VoiceError, match="the only key"):
        voice.generate_voice(settings, script, tmp_path / "n.wav")
