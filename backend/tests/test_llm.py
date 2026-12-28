import json

import httpx
import pytest

from paperpilot.llm import GroqLLM, LLMError

REPLY = {"answerable": True, "claims": [{"text": "t", "chunk_id": 1, "quote": "q"}]}


def groq(handler, cache=None):
    return GroqLLM("test-key", cache=cache or {}, transport=httpx.MockTransport(handler))


def ok(body):
    return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(body)}}]})


def test_answer_uses_strict_schema_without_streaming_and_is_cached():
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        return ok(REPLY)

    llm = groq(handler)
    chunks = [{"id": 1, "text": "q", "page": 1}]
    assert llm.answer("Q?", chunks) == REPLY
    assert llm.answer("Q?", chunks) == REPLY
    assert len(calls) == 1
    assert calls[0]["response_format"]["json_schema"]["strict"] is True
    assert "stream" not in calls[0]


def test_rate_limit_is_a_clear_error_and_not_cached():
    cache = {}
    with pytest.raises(LLMError, match="limit"):
        groq(lambda r: httpx.Response(429), cache).to_english("x")
    assert cache == {}


def test_demo_mode_does_not_glue_a_heading_onto_a_sentence():
    from paperpilot.llm import FakeLLM

    chunk = {"id": 1, "page": 3, "text": "Unit 3: Deadlocks\nA race condition depends on order.\nA deadlock needs four\nconditions."}
    claims = FakeLLM().answer("What are the four conditions for deadlock?", [chunk])["claims"]
    assert [c["text"] for c in claims] == ["A deadlock needs four conditions."]


def test_support_check_keeps_only_listed_claims():
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        return ok({"supported": [1, 7]})

    claims = [{"text": "added detail", "quote": "q1"}, {"text": "stated", "quote": "q2"}]
    assert groq(handler).supported(claims) == [False, True]
    assert calls[0]["model"] == "openai/gpt-oss-20b"
