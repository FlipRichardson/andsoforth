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
    (lambda p: p["segments"][4].update(word_budget=120), "S5: at least 150 words"),
    # the one thing to remember stays repeatable by ear (2026-12-27 run: 38 words with an em dash)
    (lambda p: p.update(one_thing_to_remember=" ".join(["word"] * 26)), "has 26 words: at most 25"),
    (lambda p: p.update(one_thing_to_remember="Grow the model \u2014 and the data \u2014 together."),
     "must not contain an em or en dash"),
])
def test_plan_hard_rules(change, message):
    p = plan_dict()
    change(p)
    with pytest.raises(ValidationError, match=message):
        _validate(p)


def _split_key_idea(n, layers=("build", "stress", "land")):
    """plan_dict with the key idea (S3, 790 words) cut into n segments; the build layer keeps
    the largest budget, since the core explanation carries the biggest budget in the episode."""
    p = deep(plan_dict())
    key = p["segments"][2]
    rest = 165                                     # above the 150-word floor
    build = key["word_budget"] - (n - 1) * rest    # and still the largest segment in the episode
    pieces = []
    for i in range(n):
        piece = {**deep(key), "word_budget": build if i == 0 else rest, "moments": [],
                 "layer": layers[i] if i < len(layers) else layers[-1],
                 "spoken_numbers": ["about one half"]}   # the example stays with piece 0
        pieces.append(piece)
    pieces[0]["moments"] = key["moments"]
    pieces[0]["spoken_numbers"] = key["spoken_numbers"]
    p["segments"][2:3] = pieces
    for i, s in enumerate(p["segments"], 1):
        s["id"] = f"S{i}"
    return p


def _split_part(part_index, n):
    """Cut any segment into n pieces of equal length, keeping its moments on the first."""
    p = deep(plan_dict())
    target = p["segments"][part_index]
    pieces = [{**deep(target), "word_budget": target["word_budget"] // n, "moments": []} for _ in range(n)]
    pieces[0]["moments"] = target["moments"]
    p["segments"][part_index:part_index + 1] = pieces
    for i, s in enumerate(p["segments"], 1):
        s["id"] = f"S{i}"
    return p


def test_segment_count_limit():
    # the key idea may be split three ways (build, stress, land); so_what carries the rest
    assert len(_validate(_split_key_idea(3)).segments) == 8
    with pytest.raises(ValidationError, match="10 segments are too many: at most 9"):
        _validate(_split_part(4, 5))      # S5, so_what, into five


@pytest.mark.parametrize("layers,message", [
    (("stress", "build", "land"), "first key_idea segment must be the 'build' layer"),
    (("build", "land", "stress"), r"must run in the order \['build', 'stress', 'land'\]"),
    (("build", "build", "stress"), "one segment per layer"),
])
def test_key_idea_layers(layers, message):
    """The key idea runs build, then stress, then land (SPEC 4, owner's review 2026-12-27)."""
    with pytest.raises(ValidationError, match=message):
        _validate(_split_key_idea(3, layers))


def test_layer_only_on_key_idea_segments():
    p = deep(plan_dict())
    p["segments"][1]["layer"] = "build"            # S2 is the problem part
    with pytest.raises(ValidationError, match="layer is for key_idea segments and required there"):
        _validate(p)
    p = deep(plan_dict())
    p["segments"][2]["layer"] = None               # S3 is key_idea
    with pytest.raises(ValidationError, match="layer is for key_idea segments and required there"):
        _validate(p)


def test_build_carries_the_largest_budget():
    """A rushed result is acceptable; a core idea that is not explained is not."""
    p = deep(plan_dict())
    p["segments"][2]["word_budget"] = 300          # key idea
    p["segments"][4]["word_budget"] = 870          # so_what takes the room
    with pytest.raises(ValidationError, match="S3 has 300 words, but S2, S4, S5 have more"):
        _validate(p)


def test_spoken_numbers_are_capped():
    p = deep(plan_dict())
    p["segments"][3]["spoken_numbers"] = ["one", "two", "three", "four"]   # no mini_example
    with pytest.raises(ValidationError, match="4 spoken_numbers, at most 3"):
        _validate(p)


def test_a_worked_example_may_say_its_own_numbers():
    """The cap killed the mini example in round 2: its arithmetic was unspeakable."""
    p = deep(plan_dict())
    assert len(p["segments"][2]["spoken_numbers"]) == 5      # the example segment, allowed
    p["segments"][2]["spoken_numbers"] += ["seven", "eight", "nine"]
    with pytest.raises(ValidationError, match="8 spoken_numbers, at most 7"):
        _validate(p)


def test_a_mini_example_whose_numbers_are_unsayable_is_a_finding():
    """Not a hard rule: matching words to digits is a guess, and a guess must not
    kill a paid run (round 3 lost three plan attempts to exactly that)."""
    from andsoforth.pipeline.review import unsayable_examples
    p = deep(plan_dict())
    for m in p["segments"][2]["moments"]:
        if m["kind"] == "mini_example":
            m["description"] = "Say the loss is a hundred over ten, so about ten."
    p["segments"][2]["spoken_numbers"] = ["zero point three four"]
    found = unsayable_examples(_validate(p))
    assert found == [
        "S3 works an example with ten, hundred, and its spoken_numbers name none of them: "
        "can the writer say the arithmetic out loud?"]
    p["segments"][2]["spoken_numbers"] = ["a hundred", "ten", "twenty"]
    assert unsayable_examples(_validate(p)) == []
    # Attention's plan wrote the example in digits and spoke it in words.
    for m in p["segments"][2]["moments"]:
        if m["kind"] == "mini_example":
            m["description"] = "Dot products 8 and 4, key dimension 16, softmax about 73%."
    p["segments"][2]["spoken_numbers"] = ["eight and four", "sixteen", "about seventy-three percent"]
    assert unsayable_examples(_validate(p)) == []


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


def test_same_lead_before_wrap_up_is_fine():
    p = Plan.model_validate(plan_dict())
    p.segments[-1].lead = p.segments[-2].lead
    assert not any("same lead" in x for x in plan_warnings(p))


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

    from andsoforth.pipeline.review import plan_checks, write_review

    write_review(ws)
    review = ws.review.read_text(encoding="utf-8")
    for heading in ("## Plan checks", "## Questions for the owner", "## Brief (source 1)", "### Method", "## Plan",
                    "| S6 | wrap_up |", "**Sign-off:** Nora", "| key_idea | 1012 | 790 |"):
        assert heading in review
    assert review.index("## Plan checks") < review.index("## Plan\n") < review.index("## Brief (source 1)")
    assert "F1 is used in" not in review  # S1, S3, S6: cold open and wrap-up repeat on purpose
    assert "  - F4: Chinchilla reaches 67.5% average accuracy on MMLU." in review  # fact text beside the plan
    assert "Prediction (S2: prediction here)" in review  # questions quote the plan

    briefs = {1: Brief.model_validate(brief_dict())}
    two = load_plan(ws.plan)
    two.segments[1].key_points[0].fact_ids = ["F1"]  # two body segments are enough to flag it
    assert ("F1 is used in 2 segments between cold open and wrap-up (S2, S3): is it said more than once?"
            in plan_checks(ws, two, briefs))
    plan = load_plan(ws.plan)
    plan.segments[3].key_points[0].fact_ids = ["F6"]  # F4, a key result, is no longer used
    plan.segments[2].key_points[0].text = "Gopher: 280B params, 300B tokens, 5.76×10^23 FLOPs, 60.0%; Chinchilla 67.5%"
    plan.segments[1].key_points[0].fact_ids = ["F1"]
    plan.segments[4].key_points[0].fact_ids = ["F1"]
    found = plan_checks(ws, plan, briefs)
    assert "F1 is used in 3 segments between cold open and wrap-up (S2, S3, S5): is it said more than once?" in found
    assert any(c.startswith("Key results not used in any segment: F4 (") for c in found)
    assert any(c.startswith("S3 has 5 numbers") for c in found)

    saved = load_plan(ws.plan)
    assert saved.signoff_by == "nora" and saved.target_words == 2250 and saved.warnings == []
    with session_scope(committed_db) as s:
        ep = s.get(Episode, episode)
        assert ep.signoff_by == "nora" and ep.title == "Smaller Model, More Data"
        assert ep.status == "stopped" and ep.current_step == 2


def test_the_build_layer_keeps_two_fifths_of_the_key_idea():
    """Round 3: with the key idea split three ways the derivation shrank to 18 % of
    the episode while a results segment grew."""
    p = _split_key_idea(3)
    key = [s for s in p["segments"] if s["part"] == "key_idea"]
    assert [s["layer"] for s in key] == ["build", "stress", "land"]
    key[0]["word_budget"], key[1]["word_budget"] = 300, 325   # build no longer the largest share
    with pytest.raises(ValidationError, match=r"has 300 of the key idea's 790 words, under 40%"):
        _validate(p)


def test_a_cold_open_may_not_spend_the_prediction():
    from andsoforth.pipeline.review import spent_prediction
    p = deep(plan_dict())
    p["segments"][0]["spoken_numbers"] = ["two hundred eighty billion", "seventy billion"]
    for m in p["segments"][1]["moments"]:
        if m["kind"] == "prediction":
            m["description"] = "Theo guesses bigger; the optimum is seventy billion parameters."
    assert spent_prediction(_validate(p)) == [
        "the cold open already says seventy billion, which S2's prediction asks the listener "
        "to guess: the reveal is spent"]
    p["segments"][0]["spoken_numbers"] = ["two hundred eighty billion"]
    assert spent_prediction(_validate(p)) == []


def test_a_comparison_needs_its_reference_point_spoken():
    """Round 4: the payoff was "smaller than Gopher" and Gopher's size was never said."""
    from andsoforth.pipeline.review import unspoken_baseline
    p = deep(plan_dict())
    for m in p["segments"][1]["moments"]:
        if m["kind"] == "prediction":
            m["description"] = ("Is the optimum bigger or smaller than Gopher's two hundred eighty "
                                "billion parameters? It is seventy billion.")
    p["segments"][1]["spoken_numbers"] = ["seventy billion"]
    assert unspoken_baseline(_validate(p)) == [
        "S2's prediction compares against two hundred eighty billion, which no segment speaks: "
        "the listener never hears the number it is measured against"]
    p["segments"][1]["spoken_numbers"].append("two hundred eighty billion")
    assert unspoken_baseline(_validate(p)) == []
