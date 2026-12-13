"""Steps 1 and 2: schemas, hard rules, sign-off rule, and a run with the fake client."""
import json
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from andsoforth.config import load_config
from andsoforth.db import session_scope
from andsoforth.llm import FakeMistralClient
from andsoforth.models import Episode
from andsoforth.pipeline.brief import Brief
from andsoforth.pipeline.plan import Plan, load_plan, next_signoff, plan_warnings
from andsoforth.pipeline.runner import run_episode
from andsoforth.pipeline.steps import default_steps
from andsoforth.pipeline.workspace import Workspace
from andsoforth.settings import REPO_ROOT

from .fixtures import brief_dict, deep, plan_context, plan_dict
from .test_prepare import META, OCR, episode  # noqa: F401 - fixture

CONFIG = load_config(REPO_ROOT / "config")


# --- brief -------------------------------------------------------------------

def test_valid_brief():
    assert len(Brief.model_validate(brief_dict()).facts) == 6


@pytest.mark.parametrize("change,message", [
    (lambda b: b["key_result_ids"].append("F9"), "F9"),
    (lambda b: b["surprises"][0]["fact_ids"].append("F12"), "F12"),
    (lambda b: b["facts"][1].update(id="F1"), "duplicate"),
    (lambda b: b["facts"][0].update(id="fact-1"), "F1, F2"),
])
def test_brief_fact_id_rules(change, message):
    b = brief_dict()
    change(b)
    with pytest.raises(ValidationError, match=message):
        Brief.model_validate(b)


# --- plan rules ----------------------------------------------------------------

def _validate(plan, **ctx):
    return Plan.model_validate(plan, context=plan_context(**ctx))


def test_valid_plan():
    assert len(_validate(plan_dict()).segments) == 6


def test_saved_plan_loads_without_context():
    broken = plan_dict()
    broken["segments"][0]["moments"] = []  # would break a rule
    Plan.model_validate(broken)  # no context: no rule check


@pytest.mark.parametrize("change,message", [
    (lambda p: p["segments"].pop(4), "missing: \\['so_what'\\]"),
    (lambda p: p["segments"].reverse(), "arc order"),
    (lambda p: p["segments"][2]["moments"].remove({"kind": "mini_example", "description": "mini_example here"}),
     "mini_example"),
    (lambda p: p["segments"][1]["moments"].append({"kind": "hook", "description": "x"}), "belongs in the cold_open"),
    (lambda p: p["segments"][0].update(word_budget=300), "cold_open word_budget"),
    (lambda p: p["segments"][2].update(word_budget=3000), "total word budget"),
    (lambda p: p["segments"][3]["key_points"][0]["fact_ids"].append("F99"), "F99"),
    (lambda p: p.update(cold_open_type="callback to an earlier episode"), "cold_open_type"),
    (lambda p: (p["segments"][3]["moments"].pop(), p["segments"][4]["moments"].pop()), "2 to 4 light_moment"),
    (lambda p: p["segments"][1].update(id="S7"), "id 'S2'"),
])
def test_plan_hard_rules(change, message):
    p = plan_dict()
    change(p)
    with pytest.raises(ValidationError, match=message):
        _validate(p)


def test_banter_off_forbids_light_moments():
    with pytest.raises(ValidationError, match="0 to 0"):
        _validate(plan_dict(), banter="off")


def test_without_cold_open():
    p = deep(plan_dict())
    p["segments"] = p["segments"][1:]
    for i, s in enumerate(p["segments"], 1):
        s["id"] = f"S{i}"
        s["moments"] = [m for m in s["moments"] if m["kind"] != "cold_open_callback"]
    p["segments"][0]["word_budget"] += 80
    p["cold_open_type"] = None
    arc = ["problem", "key_idea", "does_it_work", "so_what", "wrap_up"]
    assert _validate(p, cold_open=False, arc=arc)


def test_warnings_for_unbalanced_leads():
    p = Plan.model_validate(plan_dict())
    assert plan_warnings(p) == []
    for s in p.segments:
        s.lead = "nora"
    w = plan_warnings(p)
    assert any("Theo leads 0%" in x for x in w) and any("same lead" in x for x in w)


# --- sign-off rule --------------------------------------------------------------

def test_next_signoff_alternates(committed_db, episode):  # noqa: F811
    assert next_signoff(committed_db, episode) == "nora"  # nothing finished yet
    now = datetime.now(UTC)
    with session_scope(committed_db) as s:
        ch = s.get(Episode, episode).channel_id
        s.add(Episode(id="old", channel_id=ch, profile="standard", banter="playful", status="finished",
                      signoff_by="theo", finished_at=now - timedelta(days=2)))
        s.add(Episode(id="newer", channel_id=ch, profile="standard", banter="playful", status="finished",
                      signoff_by="nora", finished_at=now - timedelta(days=1)))
        s.add(Episode(id="unfinished", channel_id=ch, profile="standard", banter="playful",
                      signoff_by="nora"))
    assert next_signoff(committed_db, episode) == "theo"  # the newest finished one had nora
    assert next_signoff(committed_db, "newer") == "nora"  # an episode never counts itself


# --- steps 1 and 2 with the fake client ---------------------------------------

def test_steps_0_to_2(committed_db, episode, tmp_path):  # noqa: F811
    client = FakeMistralClient(
        {"metadata": [META], "brief": [brief_dict()],
         "plan": [{**plan_dict(), "cold_open_type": "a joke"}, plan_dict()]},  # first plan breaks a rule
        ocr_response=OCR,
    )
    run_episode(episode, steps=default_steps(), data_dir=tmp_path / "data", config=CONFIG,
                client=client, engine=committed_db, to_step=2, say=lambda m: None)

    ws = Workspace(tmp_path / "data", episode)
    assert json.loads(ws.brief(1).read_text(encoding="utf-8"))["facts"][0]["id"] == "F1"

    # the brief prompt got all three parts in their tags
    brief_prompt = client.requests_for("brief")[0].messages[1]["content"]
    assert "<main_text>" in brief_prompt and "Large models are undertrained" in brief_prompt
    assert "<references>" in brief_prompt and "Kaplan" in brief_prompt
    assert "<appendix>" in brief_prompt and "MassiveText" in brief_prompt

    # the plan was asked twice: the rule violation went back to the model
    plan_requests = client.requests_for("plan")
    assert len(plan_requests) == 2
    assert "cold_open_type must be one of" in plan_requests[1].messages[-1]["content"]
    plan_prompt = plan_requests[0].messages[1]["content"]
    assert "Nora says the last words" in plan_prompt
    assert "target 2250 words" in plan_prompt
    assert "callback to an earlier episode" not in plan_prompt  # no show memory yet
    assert "NORA:" in plan_prompt and "Compared to what?" in plan_prompt  # character cards

    from andsoforth.pipeline.review import write_review

    write_review(ws)
    review = ws.review.read_text(encoding="utf-8")
    for heading in ("## Questions for the owner", "## Brief (source 1)", "### Method", "## Plan",
                    "| S6 | wrap_up |", "**Sign-off:** Nora"):
        assert heading in review

    saved = load_plan(ws.plan)
    assert saved.signoff_by == "nora" and saved.target_words == 2250 and saved.warnings == []
    with session_scope(committed_db) as s:
        ep = s.get(Episode, episode)
        assert ep.signoff_by == "nora" and ep.title == "Smaller Model, More Data"
        assert ep.status == "stopped" and ep.current_step == 2
