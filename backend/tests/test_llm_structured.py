"""Structured output, validation retries, the call log and the fake client."""
import json

import pytest
from pydantic import BaseModel, Field

from andsoforth.llm import FakeMistralClient, LlmLog, LlmValidationError, MistralError, chat_json

from .conftest import FAKE_KEY


class Answer(BaseModel):
    title: str
    score: int = Field(ge=0, le=10)


MSGS = [{"role": "system", "content": "be brief"}, {"role": "user", "content": "rate it"}]


def _call(client, log, **kw):
    return chat_json(client, Answer, MSGS, step="brief", model="mistral-large-latest",
                     temperature=0.2, log=log, **kw)


def test_valid_first_time(tmp_path):
    client = FakeMistralClient({"brief": [{"title": "ok", "score": 7}]})
    log = LlmLog(tmp_path / "llm_log")
    assert _call(client, log) == Answer(title="ok", score=7)

    req = client.requests[0]
    assert req.response_format["type"] == "json_schema"
    assert req.response_format["json_schema"]["name"] == "Answer"
    assert req.response_format["json_schema"]["schema"]["properties"]["score"]["maximum"] == 10

    files = sorted((tmp_path / "llm_log").iterdir())
    assert [f.name for f in files] == ["001_brief_a1.json"]
    entry = json.loads(files[0].read_text(encoding="utf-8"))
    assert entry["messages"] == MSGS
    assert entry["model_requested"] == "mistral-large-latest"
    assert entry["model_used"] == "fake-large"
    assert entry["temperature"] == 0.2
    assert entry["usage"]["completion_tokens"] > 0
    assert entry["error"] is None


def test_validation_error_goes_back_to_the_model(tmp_path):
    client = FakeMistralClient({"brief": ['{"title": "x", "score": 42}', "not json", {"title": "x", "score": 4}]})
    log = LlmLog(tmp_path / "llm_log")
    assert _call(client, log).score == 4

    assert len(client.requests) == 3
    retry = client.requests[1].messages
    assert retry[:2] == MSGS
    assert retry[2] == {"role": "assistant", "content": '{"title": "x", "score": 42}'}
    assert "score" in retry[3]["content"] and "less than or equal to 10" in retry[3]["content"]

    names = [f.name for f in sorted((tmp_path / "llm_log").iterdir())]
    assert names == ["001_brief_a1.json", "002_brief_a2.json", "003_brief_a3.json"]
    first = json.loads((tmp_path / "llm_log" / names[0]).read_text(encoding="utf-8"))
    assert "score" in first["error"]


def test_gives_up_after_max_retries(tmp_path):
    client = FakeMistralClient({"brief": ["{}", "{}", "{}"]})
    log = LlmLog(tmp_path / "llm_log")
    with pytest.raises(LlmValidationError, match="3 attempts"):
        _call(client, log, max_retries=2)
    assert len(list((tmp_path / "llm_log").iterdir())) == 3


def test_api_error_is_logged_and_raised(tmp_path):
    client = FakeMistralClient()  # nothing queued -> MistralError
    log = LlmLog(tmp_path / "llm_log")
    with pytest.raises(MistralError):
        _call(client, log)
    entry = json.loads(next((tmp_path / "llm_log").iterdir()).read_text(encoding="utf-8"))
    assert "no response queued" in entry["error"]


def test_label_and_totals(tmp_path):
    client = FakeMistralClient({"brief": [{"title": "a", "score": 1}, {"title": "b", "score": 2}]})
    log = LlmLog(tmp_path / "llm_log")
    _call(client, log, label="Segment 2: Key idea")
    _call(client, log)
    names = sorted(p.name for p in (tmp_path / "llm_log").iterdir())
    assert names == ["001_brief_segment-2-key-idea_a1.json", "002_brief_a1.json"]
    totals = log.totals()
    assert totals.calls == 2 and totals.prompt_tokens > 0


def test_cached_and_reasoning_tokens_per_step(tmp_path):
    """The session report (milestone 1.12) needs cached and reasoning tokens per step.
    Both sit in Mistral's usage_raw: caching warms up over the first calls, and
    reasoning is billed as completion tokens."""
    folder = tmp_path / "llm_log"
    folder.mkdir()

    def entry(number, step, prompt, completion, cached, reasoning, seconds):
        (folder / f"{number:03d}_{step}_a1.json").write_text(json.dumps({
            "step": step,
            "usage": {"prompt_tokens": prompt, "completion_tokens": completion},
            "usage_raw": {"prompt_tokens_details": {"cached_tokens": cached},
                          "completion_tokens_details": {"reasoning_tokens": reasoning}},
            "duration_s": seconds,
        }), encoding="utf-8")

    entry(1, "brief", 32_100, 10_522, 0, 3_239, 76.0)
    entry(2, "dialogue", 20_000, 9_000, 0, 8_000, 120.0)
    entry(3, "dialogue", 30_000, 9_000, 25_000, 8_000, 180.0)

    log = LlmLog(folder)
    totals = log.totals()
    assert (totals.calls, totals.prompt_tokens, totals.completion_tokens) == (3, 82_100, 28_522)
    assert totals.cached_tokens == 25_000 and totals.reasoning_tokens == 19_239
    assert totals.line() == "3 calls, 82,100 in (25,000 cached), 28,522 out (19,239 reasoning), 6 min"

    by_step = log.by_step()
    assert list(by_step) == ["brief", "dialogue"]          # the order the steps first ran
    assert by_step["dialogue"].calls == 2
    assert by_step["dialogue"].cached_tokens == 25_000     # the cache warmed up on the second call
    assert by_step["brief"].line().startswith("1 call, ")  # not "1 calls"


def test_totals_survive_logs_without_usage(tmp_path):
    """A failed call is logged without usage; it must not break the report."""
    folder = tmp_path / "llm_log"
    folder.mkdir()
    (folder / "001_brief_a1.json").write_text(json.dumps({"step": "brief", "error": "boom"}), encoding="utf-8")
    totals = LlmLog(folder).totals()
    assert totals.calls == 1 and totals.prompt_tokens == 0 and totals.cached_tokens == 0


def test_key_never_written_to_log(tmp_path):
    client = FakeMistralClient({"brief": ["bad", {"title": "a", "score": 1}]})
    log = LlmLog(tmp_path / "llm_log")
    _call(client, log)
    for path in (tmp_path / "llm_log").iterdir():
        assert FAKE_KEY not in path.read_text(encoding="utf-8")


def test_fake_callable_response_sees_the_request():
    client = FakeMistralClient({"brief": [lambda req: {"title": req.model, "score": 0}]})
    assert _call(client, None).title == "mistral-large-latest"
