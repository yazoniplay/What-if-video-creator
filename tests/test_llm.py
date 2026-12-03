from types import SimpleNamespace
from unittest.mock import patch

import pytest

from whatif import llm


SETTINGS = SimpleNamespace(groq_api_key="test-key", llm_model="test-model")
MESSAGES = [llm.Message("user", "test")]


def test_empty_groq_message_is_retried_once_then_returns_text():
    responses = iter([
        {"choices": [{"message": {"content": ""}, "finish_reason": "stop"}]},
        {"choices": [{"message": {"content": "valid response"}, "finish_reason": "stop"}]},
    ])

    with patch.object(llm, "_post", side_effect=lambda *_: next(responses)) as post:
        with patch.object(llm.time, "sleep") as sleep:
            result = llm.run_model(SETTINGS, MESSAGES)

    assert result == "valid response"
    assert post.call_count == 2
    sleep.assert_called_once_with(llm.RETRY_DELAYS[0])


def test_repeated_empty_groq_message_fails_without_more_retries():
    empty = {"choices": [{"message": {"content": None}, "finish_reason": "stop"}]}

    with patch.object(llm, "_post", return_value=empty) as post:
        with patch.object(llm.time, "sleep"):
            with pytest.raises(llm.LLMError, match="empty assistant message after one retry"):
                llm.run_model(SETTINGS, MESSAGES)

    assert post.call_count == 2


def test_missing_choices_is_treated_as_an_empty_response():
    with patch.object(llm, "_post", return_value={}) as post:
        with patch.object(llm.time, "sleep"):
            with pytest.raises(llm.LLMError, match="empty assistant message after one retry"):
                llm.run_model(SETTINGS, MESSAGES)

    assert post.call_count == 2
