import dataclasses
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from whatif import direct, llm
from whatif.config import Settings

ROOT = Path(__file__).resolve().parent.parent

SCRIPT = {"title": "t", "beats": [
    {"narration": "Your mother goes into labour at the hospital tonight.", "emphasis": ["mother"],
     "setting": "delivery room", "characters": ["Mother", "Father"],
     "dialogue": [{"speaker": "girl_1", "text": "It is time."}, {"speaker": "boy_1", "text": "Breathe."}]},
    {"narration": "The next morning the street outside is quiet.", "emphasis": [],
     "setting": "city street at dawn", "characters": ["Father"], "dialogue": []},
]}


def _settings():
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    return Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})


def _model(monkeypatch, replies):
    queue = iter(replies)
    monkeypatch.setattr(llm, "run_model", lambda settings, messages: next(queue))


def test_directs_scenes_and_maps_voices(monkeypatch):
    cast = {"cast": [
        {"name": "Mother", "outfit": "#451f3e", "hair": "long", "voice": "girl_1"},
        {"name": "Father", "outfit": "#40562f", "hair": "short", "voice": "boy_1"}]}
    scenes = {"scenes": [
        {"setting": "hospital", "time_of_day": "night",
         "characters": [{"name": "Mother", "pose": "hands_on_head", "expression": "worried"}]},
        {"setting": "street", "time_of_day": "dusk", "characters": [{"name": "Father", "pose": "moonwalk"}]}]}
    _model(monkeypatch, [json.dumps({"tracker": None}), json.dumps(cast), json.dumps(scenes)])
    out = direct.direct_scenes(_settings(), SCRIPT)
    assert {c["name"]: c["voice"] for c in out["cast"]} == {"MOTHER": "girl_1", "FATHER": "boy_1"}
    first, second = out["scenes"]
    assert first["setting"] == "hospital" and first["time_of_day"] == "night"
    assert [c["label"] for c in first["characters"]] == ["MOTHER", "FATHER"]
    assert first["characters"][0]["pose"] == "hands_on_head"
    assert first["characters"][0]["facing"] == "right" and first["characters"][1]["facing"] == "left"
    assert first["highlight"] == "mother"
    # The place changed, so Father is labelled again; the invalid pose falls back to standing.
    assert second["characters"][0]["label"] == "FATHER" and second["characters"][0]["pose"] == "stand"


def test_falls_back_when_model_output_is_unusable(monkeypatch):
    _model(monkeypatch, ["nope"] * 8)
    logs: list[str] = []
    out = direct.direct_scenes(_settings(), SCRIPT, log=logs.append)
    assert [s["setting"] for s in out["scenes"]] == ["hospital", "street"]
    assert all(len(s["characters"]) <= 2 for s in out["scenes"])
    assert any("keyword rules" in m for m in logs)
    # Speakers are still mapped, from who is on screen when they talk.
    assert {c["voice"] for c in out["cast"]} == {"girl_1", "boy_1"}


def test_caption_uses_the_clause_with_the_emphasis():
    text = "You wake to morning light; Mom has breakfast ready, and the empty seat shows no father."
    caption, highlight = direct._caption(text, ["father"])
    assert highlight == "father" and caption.endswith("father.") and len(caption.split()) <= direct.CAPTION_WORDS
    short, none = direct._caption("Nothing special here. More.", [])
    assert short == "Nothing special here." and none == ""


def test_labels_return_when_the_setting_changes(monkeypatch):
    _model(monkeypatch, ["nope"] * 8)
    script = {"beats": [
        {"narration": "A.", "setting": "kitchen", "characters": ["Mom"]},
        {"narration": "B.", "setting": "kitchen", "characters": ["Mom"]},
        {"narration": "C.", "setting": "school", "characters": ["Mom"]}]}
    labels = [s["characters"][0]["label"] for s in direct.direct_scenes(_settings(), script)["scenes"]]
    assert labels == ["MOM", None, "MOM"]


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="rsvg-convert missing")
def test_scenes_cli_renders_frames_with_timeline(tmp_path):
    script = tmp_path / "script.json"
    script.write_text(json.dumps(SCRIPT))
    directed = tmp_path / "scenes.json"
    directed.write_text(json.dumps({"cast": [], "scenes": [
        {"setting": "hospital", "characters": [{"label": "MOTHER", "x": 0.5}], "caption": "hi", "highlight": ""},
        {"setting": "street", "characters": [], "caption": "", "highlight": ""}]}))
    timings = tmp_path / "t.json"
    timings.write_text(json.dumps({"segments": [
        {"beat": 1, "start": 0.0, "duration": 4.0}, {"beat": 1, "start": 4.0, "duration": 1.0},
        {"beat": 2, "start": 5.0, "duration": 3.0}]}))
    out = tmp_path / "frames"
    r = subprocess.run([sys.executable, "-m", "whatif.cli", "scenes", str(script), "--directed", str(directed),
                        "--timings", str(timings), "--out-dir", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    timeline = json.loads((out / "timeline.json").read_text())
    assert [(t["beat"], t["start"], t["end"]) for t in timeline] == [(1, 0.0, 5.0), (2, 5.0, 8.0)]
    assert (out / "beat_001.png").exists() and (out / "beat_002.png").exists()


def test_counter_is_kept_only_when_its_number_is_in_the_narration(monkeypatch):
    script = {"beats": [
        {"narration": "By then the baby has learned 1,259 words.", "setting": "kitchen", "characters": ["Baby"]},
        {"narration": "By then the baby has learned many words.", "setting": "kitchen", "characters": ["Baby"]}]}
    cast = {"cast": [{"name": "Baby", "outfit": "#aac4e6", "hair": "short"}]}
    counter = {"label": "WORDS LEARNED", "from": 0, "to": 1259}
    scenes = {"scenes": [{"setting": "home", "counter": counter, "characters": []},
                         {"setting": "home", "counter": counter, "characters": []}]}
    _model(monkeypatch, [json.dumps({"tracker": None}), json.dumps(cast), json.dumps(scenes)])
    out = direct.direct_scenes(_settings(), script)["scenes"]
    assert out[0]["counter"]["to"] == 1259.0
    assert "counter" not in out[1]  # number not stated in the narration: dropped
