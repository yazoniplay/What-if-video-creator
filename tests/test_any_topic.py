import dataclasses
import json

from whatif import llm, research, script
from whatif.config import Settings


def _settings(**over):
    base = {f.name: (f.default if f.default is not dataclasses.MISSING else None) for f in dataclasses.fields(Settings)}
    return Settings(**{**base, "groq_api_key": "g", "cartesia_api_key": "c", **over})


def _beats(n=14):
    return {"beats": [{"narration": " ".join(["word"] * 20) + ".", "emphasis": [], "setting": "kitchen",
                       "characters": ["boy_1"], "dialogue": [{"speaker": "boy_1", "text": "Hi."}] if i < 3 else []}
                      for i in range(n)]}


def _run(monkeypatch, grounded, key):
    prompts = []

    def fake(settings, messages):
        prompts.append(messages[0].content)
        if messages[0].content.startswith("You plan"):
            return json.dumps({"title": "T", "grounded": grounded,
                               "chapters": [{"heading": f"H{i}", "summary": "s"} for i in range(4)]})
        return json.dumps(_beats())

    def no_search(*a, **k):
        raise research.ResearchError("should not search")

    monkeypatch.setattr(llm, "run_model", fake)
    monkeypatch.setattr(research, "search", no_search)
    result = script.generate_script(_settings(tavily_api_key=key), "you forgot a memory per skill", minutes=1.0)
    return result, prompts


def test_imaginative_premise_needs_no_research_and_is_funny(monkeypatch):
    result, prompts = _run(monkeypatch, grounded=False, key="")
    assert result.beats and result.sources == []
    chapter_prompt = prompts[-1]
    assert "HUMOR AND TWISTS" in chapter_prompt and "FICTIONAL PREMISE" in chapter_prompt
    assert "FACTUAL INTEGRITY" not in chapter_prompt


def test_grounded_premise_without_key_degrades_instead_of_failing(monkeypatch):
    result, prompts = _run(monkeypatch, grounded=True, key="")
    assert result.beats and "FICTIONAL PREMISE" in prompts[-1]


def test_failed_research_falls_back_per_chapter(monkeypatch):
    result, prompts = _run(monkeypatch, grounded=True, key="t")
    assert result.beats and "FICTIONAL PREMISE" in prompts[-1]
