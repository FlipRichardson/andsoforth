"""Step 3: segment rules, length retry, resume, and the prompt per segment."""
import pytest
from pydantic import ValidationError

from andsoforth.config import load_config
from andsoforth.llm import FakeMistralClient
from andsoforth.pipeline.dialogue import SegmentDialogue, ends_with_catchphrase, load_dialogue
from andsoforth.pipeline.runner import run_episode
from andsoforth.pipeline.steps import default_steps
from andsoforth.pipeline.workspace import Workspace
from andsoforth.settings import REPO_ROOT

from .fixtures import brief_dict, plan_dict
from .test_prepare import META, OCR, episode  # noqa: F401 - fixture

CONFIG = load_config(REPO_ROOT / "config")
OTHER = {"nora": "theo", "theo": "nora"}
CATCH = "and so on, and so forth"


def reply(first, words, *, turns=None, last=None, ending=None, facts=("F1",)):
    """A segment answer with about `words` words, alternating speakers from `first`."""
    n = turns or max(2, round(words / 30))
    speakers = [first if i % 2 == 0 else OTHER[first] for i in range(n)]
    if last and speakers[-1] != last:
        speakers.append(last)
    per = max(1, words // len(speakers))
    out = [{"speaker": sp, "text": " ".join(["word"] * per), "fact_ids": list(facts) if i == 0 else []}
           for i, sp in enumerate(speakers)]
    if ending:
        out[-1]["text"] = " ".join(["word"] * max(1, per - len(ending.split()))) + " " + ending
    return {"turns": out}


# --- rules ----------------------------------------------------------------------

def _ctx(**kw):
    ctx = {"previous_speaker": None, "cold_open": False, "signoff": None, "catchphrase": CATCH,
           "fact_ids": {"F1", "F2"}}
    ctx.update(kw)
    return ctx


def test_catchphrase_must_end_the_turn():
    assert ends_with_catchphrase("And then it's scaling laws, and so on, and so forth.", CATCH)
    assert ends_with_catchphrase("...and so on and so forth!", CATCH)
    assert not ends_with_catchphrase("And so on, and so forth. Bye everyone.", CATCH)


@pytest.mark.parametrize("answer,ctx,message", [
    (reply("nora", 60), _ctx(previous_speaker="nora"), "must not be nora's"),
    (reply("nora", 100, turns=5), _ctx(cold_open=True), "two to four turns, not 5"),
    (reply("nora", 60, facts=("F9",)), _ctx(), "F9"),
    (reply("nora", 60, last="theo", ending=CATCH + "."), _ctx(signoff="nora"), "the last turn must be nora's"),
    (reply("nora", 60, last="nora", ending="goodbye."), _ctx(signoff="nora"), "must end with the catchphrase"),
])
def test_segment_rules(answer, ctx, message):
    with pytest.raises(ValidationError, match=message):
        SegmentDialogue.model_validate(answer, context=ctx)


def test_valid_last_segment():
    answer = reply("theo", 60, last="nora", ending=f"and then it's data, {CATCH}.")
    assert SegmentDialogue.model_validate(answer, context=_ctx(signoff="nora", previous_speaker="nora"))


# --- step 3 with the fake client ----------------------------------------------------

def _good_replies():
    """One valid answer per segment of plan_dict, each starting with the other speaker."""
    segs = plan_dict()["segments"]
    out, prev = {}, None
    for i, seg in enumerate(segs):
        last_seg = i == len(segs) - 1
        r = reply(OTHER[prev] if prev else "nora", seg["word_budget"],
                  turns=3 if seg["part"] == "cold_open" else None,
                  last="nora" if last_seg else None,
                  ending=f"and that's the rule, {CATCH}." if last_seg else None)
        out[seg["id"]] = r
        prev = r["turns"][-1]["speaker"]
    return out


def test_step_3(committed_db, episode, tmp_path):  # noqa: F811
    good = _good_replies()
    wrong_first = reply(good["S1"]["turns"][-1]["speaker"], 330)  # same speaker as S1's last turn
    s5_short = reply(OTHER[good["S4"]["turns"][-1]["speaker"]], 120)
    good["S6"] = reply(OTHER[s5_short["turns"][-1]["speaker"]], 220, last="nora",
                       ending=f"and that's the rule, {CATCH}.")
    client = FakeMistralClient(
        {"metadata": [META], "brief": [brief_dict()], "plan": [plan_dict()],
         "dialogue": [good["S1"],
                      wrong_first, good["S2"],                   # rule violation -> back to the model
                      good["S3"],
                      reply(OTHER[good["S3"]["turns"][-1]["speaker"]], 100), good["S4"],  # too short -> length retry
                      reply(OTHER[good["S4"]["turns"][-1]["speaker"]], 100),
                      s5_short,                                   # still too short: kept, warning
                      good["S6"]]},
        ocr_response=OCR,
    )
    data = tmp_path / "data"
    run_episode(episode, steps=default_steps(), data_dir=data, config=CONFIG, client=client,
                engine=committed_db, to_step=3, say=lambda m: None)

    ws = Workspace(data, episode)
    d = load_dialogue(ws.dialogue)
    assert [s.id for s in d.segments] == ["S1", "S2", "S3", "S4", "S5", "S6"]
    s4, s5 = d.segments[3], d.segments[4]
    assert s4.length_retry and not s4.warnings
    assert s5.length_retry and "budget of 380" in s5.warnings[0] and "first try: 99" in s5.warnings[0]
    assert d.segments[-1].turns[-1].speaker == "nora"
    assert sorted(p.name for p in ws.segments_dir.iterdir())[0] == "S1.json"

    reqs = client.requests_for("dialogue")
    assert len(reqs) == 9
    system, s1 = reqs[0].messages[0]["content"], reqs[0].messages[1]["content"]
    assert "delve" in system and "Never start a turn with a one-word sentence" in system
    assert "This is the cold open" in s1 and "(nothing yet: this is the first segment)" in s1
    assert "short greeting" not in s1
    s2_retry = reqs[2].messages
    assert "the first turn must not be" in s2_retry[-1]["content"]
    s2 = s2_retry[1]["content"]
    assert "short greeting" in s2 and "spoke last in the previous segment" in s2
    s3 = reqs[3].messages[1]["content"]
    assert "[S2 problem: Part 2]" in s3 and "[S1 cold_open: Part 1]" in s3  # the dialogue so far
    assert "short greeting" not in s3
    assert "has 99 words, but its budget is 450" in reqs[5].messages[-1]["content"]
    s6 = reqs[8].messages[1]["content"]
    assert "Nora has the last turn" in s6
    # the stable context comes first, so prompt caching can reuse it
    assert s6.index("<paper") < s6.index("<brief") < s6.index("<plan>") < s6.index("<dialogue_so_far>") \
        < s6.index("<segment>")
    logs = sorted(p.name for p in ws.llm_log_dir.iterdir() if "dialogue" in p.name)
    assert len(logs) == 9 and "009_dialogue_s4-length_a1.json" in logs

    from andsoforth.pipeline.review import write_review

    write_review(ws)
    review = ws.review.read_text(encoding="utf-8")
    assert "Dialogue, S5: 120 words for a budget of 380" in review
    assert review.index("## Script (dialogue, step 3)") < review.index("## Plan\n")
    assert "### S4 Part 4 (does_it_work, lead Theo, " in review and "after a length retry)" in review
    assert "<sub>F1</sub>" in review
    assert review.index("## Script checks") < review.index("## Plan checks")

    # resume: a lost segment is written again, the others are kept
    ws.dialogue.unlink()
    (ws.segments_dir / "S6.json").unlink()
    client.add("dialogue", good["S6"])
    run_episode(episode, steps=default_steps(), data_dir=data, config=CONFIG, client=client,
                engine=committed_db, to_step=3, say=lambda m: None)
    assert len(client.requests_for("dialogue")) == 10
    assert load_dialogue(ws.dialogue).segments[4].warnings == s5.warnings


def test_max_segments_writes_a_partial_script_and_keeps_it(committed_db, episode, tmp_path):  # noqa: F811
    """Two segments now, the rest later: the paid two are reused, not rewritten."""
    good = _good_replies()
    client = FakeMistralClient(
        {"metadata": [META], "brief": [brief_dict()], "plan": [plan_dict()],
         "dialogue": [good[f"S{n}"] for n in range(1, 7)]},
        ocr_response=OCR,
    )
    data = tmp_path / "data"
    kw = dict(steps=default_steps(), data_dir=data, config=CONFIG, client=client,
              engine=committed_db, say=lambda m: None)
    run_episode(episode, to_step=3, max_segments=2, **kw)

    ws = Workspace(data, episode)
    d = load_dialogue(ws.dialogue)
    assert [s.id for s in d.segments] == ["S1", "S2"] and d.partial
    assert d.words > 100  # real segments, not stubs
    assert len(client.requests_for("dialogue")) == 2
    # S2 is not told it ends the episode, so no sign-off is written into the middle.
    assert "last turn" not in client.requests_for("dialogue")[-1].messages[1]["content"]

    run_episode(episode, to_step=3, **kw)  # the same episode, now every segment
    d = load_dialogue(ws.dialogue)
    assert [s.id for s in d.segments] == ["S1", "S2", "S3", "S4", "S5", "S6"]
    assert not d.partial
    assert len(client.requests_for("dialogue")) == 6  # S1 and S2 were not paid for twice
