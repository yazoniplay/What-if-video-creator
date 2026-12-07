import dataclasses
import json

import pytest

from whatif import announce, llm, script
from whatif.config import Settings


def _settings():
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    return Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c"})


def _short(n=11, dialogue=5, places=4):
    beats = []
    for i in range(n):
        beat = {"narration": "The duck files a very official complaint again today.", "emphasis": ["duck"],
                "setting": ["kitchen", "street", "park", "office"][i % places], "characters": ["boy_1"], "dialogue": []}
        if i < dialogue:
            beat["dialogue"] = [{"speaker": "boy_1", "text": "Not again."}]
        beats.append(beat)
    return json.dumps({"title": "The Duck Union", "beats": beats})


def test_short_is_written_in_one_pass_without_research(monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "run_model", lambda s, m: calls.append(m[0].content) or _short(14))
    result = script.generate_short(_settings(), "ducks unionised", seconds=40)
    assert len(calls) == 1 and "comedy writer" in calls[0]
    assert result.format == "short" and result.title == "The Duck Union" and result.sources == []


def test_short_rejects_thin_or_flat_scripts_and_retries(monkeypatch):
    replies = iter([_short(14, dialogue=1), _short(14, places=1), _short(14)])
    monkeypatch.setattr(llm, "run_model", lambda s, m: next(replies))
    assert len(script.generate_short(_settings(), "x", seconds=40).beats) == 14


def test_short_length_limits():
    with pytest.raises(script.ScriptError):
        script.generate_short(_settings(), "x", seconds=5)


def test_short_has_no_title_or_chapter_cards():
    data = {"title": "T", "format": "short", "beats": [{"narration": "a", "chapter": "H"}] * 3}
    assert announce.plan_for(data) == {}
    assert announce.plan_for({**data, "format": "long"})
