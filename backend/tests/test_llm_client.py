"""MistralClient against a mock transport: no network, no cost."""
import base64
import json

import httpx
import pytest
from pydantic import SecretStr

from andsoforth.llm import ChatRequest, LlmTruncatedError, MistralClient, MistralError

from .conftest import FAKE_KEY


def _chat_body(content="hello", finish="stop", model="mistral-large-2512"):
    return {
        "model": model,
        "choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": finish}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15},
    }


def _client(handler, **kw) -> tuple[MistralClient, list[float]]:
    sleeps: list[float] = []
    client = MistralClient(
        SecretStr(FAKE_KEY), transport=httpx.MockTransport(handler), sleep=sleeps.append, **kw
    )
    return client, sleeps


REQ = ChatRequest(messages=[{"role": "user", "content": "hi"}], model="mistral-large-latest",
                  temperature=0.2, step="brief")


def test_chat_sends_request_and_parses_result():
    seen = {}

    def handler(request: httpx.Request):
        seen["auth"] = request.headers["authorization"]
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=_chat_body())

    client, _ = _client(handler)
    result = client.chat(REQ)

    assert seen["auth"] == f"Bearer {FAKE_KEY}"
    assert seen["path"] == "/v1/chat/completions"
    assert seen["body"] == {"model": "mistral-large-latest", "temperature": 0.2,
                            "messages": [{"role": "user", "content": "hi"}]}
    assert "step" not in seen["body"]
    assert result.content == "hello"
    assert result.model == "mistral-large-2512"
    assert (result.usage.prompt_tokens, result.usage.completion_tokens) == (12, 3)


def test_retries_on_429_and_5xx_then_succeeds():
    responses = iter([
        httpx.Response(429, headers={"retry-after": "3"}, text="slow down"),
        httpx.Response(503, text="busy"),
        httpx.Response(200, json=_chat_body()),
    ])
    client, sleeps = _client(lambda r: next(responses))
    assert client.chat(REQ).content == "hello"
    assert sleeps[0] == 3.0  # Retry-After honoured
    assert len(sleeps) == 2


def test_network_errors_are_retried():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ConnectError("boom", request=request)
        return httpx.Response(200, json=_chat_body())

    client, sleeps = _client(handler)
    assert client.chat(REQ).content == "hello"
    assert len(sleeps) == 1


def test_read_timeout_is_not_retried():
    """The request reached Mistral, which may still bill the answer: a retry would pay twice."""
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        raise httpx.ReadTimeout("slow", request=request)

    client, sleeps = _client(handler)
    with pytest.raises(MistralError, match="not retried"):
        client.chat(REQ)
    assert calls["n"] == 1 and sleeps == []


def test_client_error_is_not_retried_and_hides_key():
    client, sleeps = _client(lambda r: httpx.Response(400, text='{"message": "bad schema"}'))
    with pytest.raises(MistralError) as exc:
        client.chat(REQ)
    assert exc.value.status == 400
    assert "bad schema" in str(exc.value)
    assert FAKE_KEY not in str(exc.value)
    assert FAKE_KEY not in repr(client)
    assert sleeps == []


def test_gives_up_after_max_attempts():
    client, sleeps = _client(lambda r: httpx.Response(500, text="down"), max_attempts=3)
    with pytest.raises(MistralError, match="HTTP 500"):
        client.chat(REQ)
    assert len(sleeps) == 2


def test_truncated_output_raises():
    client, _ = _client(lambda r: httpx.Response(200, json=_chat_body(finish="length")))
    with pytest.raises(LlmTruncatedError):
        client.chat(REQ)


def test_reasoning_chunks_are_kept_apart_from_the_answer():
    body = _chat_body()
    body["choices"][0]["message"]["content"] = [
        {"type": "thinking", "thinking": [{"type": "text", "text": "let me think"}]},
        {"type": "text", "text": '{"a": 1}'},
    ]
    body["usage"]["completion_tokens_details"] = {"reasoning_tokens": 40}
    client, _ = _client(lambda r: httpx.Response(200, json=body))
    result = client.chat(REQ)
    assert result.content == '{"a": 1}'
    assert result.other_content[0]["type"] == "thinking"
    assert result.usage_raw["completion_tokens_details"] == {"reasoning_tokens": 40}


def test_missing_key_is_refused():
    with pytest.raises(MistralError, match="not set"):
        MistralClient(SecretStr(""))


def test_ocr_sends_pdf_as_data_url():
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"pages": [{"index": 0, "markdown": "# Title"}]})

    client, _ = _client(handler)
    out = client.ocr(b"%PDF-1.7 fake", "mistral-ocr-latest")

    assert seen["path"] == "/v1/ocr"
    doc = seen["body"]["document"]
    assert doc["type"] == "document_url"
    assert base64.b64decode(doc["document_url"].split(",", 1)[1]) == b"%PDF-1.7 fake"
    assert seen["body"]["model"] == "mistral-ocr-latest"
    assert out["pages"][0]["markdown"] == "# Title"
