"""Steps 4 and 5: editor notes and rewrite, fact check with corrections, review.md, resume."""
import pytest
from pydantic import ValidationError

from andsoforth.db import session_scope
from andsoforth.llm import FakeMistralClient
from andsoforth.models import Episode
from andsoforth.pipeline.dialogue import Dialogue, load_dialogue
from andsoforth.pipeline.editor import EditorNotes, load_notes
from andsoforth.pipeline.factcheck import FactCheck, apply_corrections, load_factcheck
from andsoforth.pipeline.runner import load_settings, reset_from, run_episode
from andsoforth.pipeline.steps import default_steps
from andsoforth.pipeline.workspace import Workspace

from .fixtures import brief_dict, plan_dict
from .test_dialogue import CATCH, CONFIG, OTHER, _good_replies, reply
from .test_prepare import META, OCR, episode  # noqa: F401 - fixture

IDS = ["S1", "S2", "S3", "S4", "S5", "S6"]


def notes(actions: dict[str, str]) -> dict:
    return {"overall": "Short and repetitive; S4 is a quiz.",
            "segments": [{"id": sid, "action": a, "cut": [f"{sid}.2: said in S2.1 already"],
                          "add": ["the reason it works"], "restyle": [], "keep": [f"{sid}.1"]}
                         for sid, a in actions.items()]}


def first(seg_reply) -> str:
    return seg_reply["turns"][0]["speaker"]


def last(seg_reply) -> str:
    return seg_reply["turns"][-1]["speaker"]


def test_notes_must_cover_the_plan_in_order():
    ctx = {"segment_ids": IDS}
    EditorNotes.model_validate(notes(dict.fromkeys(IDS, "rewrite")), context=ctx)
    swapped = notes(dict.fromkeys(["S2", "S1", "S3", "S4", "S5", "S6"], "rewrite"))
    with pytest.raises(ValidationError, match="in the plan's order"):
        EditorNotes.model_validate(swapped, context=ctx)


def _check_ctx():
    return {"turns": {"S1.1", "S1.2", "S2.1"}, "last_turn": "S2.1", "catchphrase": CATCH,
            "fact_ids": {"F1", "F2"}, "must_audit": ["S1.1", "S2.1"]}


def _audit(turn, verdict="correct"):
    return {"turn": turn, "claim": "a claim", "category": "result", "evidence": "Table 1, page 2",
            "verdict": verdict}


def _check(findings, audit=None):
    """A fact check whose audit covers the required turns and flags exactly the findings' turns."""
    if audit is None:
        flagged = {f["turn"] for f in findings}
        audit = [_audit(t, "wrong" if t in flagged else "correct")
                 for t in dict.fromkeys(["S1.1", "S2.1", *flagged])]
    return {"audit": audit, "method_check": "Fine.", "findings": findings}


def _finding(turn, text="Corrected words here.", facts=("F1",)):
    return {"turn": turn, "claim": "a claim", "problem": "not in the paper (Section 3, page 4)",
            "kind": "wrong", "corrected_text": text, "fact_ids": list(facts)}


@pytest.mark.parametrize("answer,message", [
    (_check([_finding("S9.1")]), "S9.1: no such turn"),
    (_check([_finding("S1.1"), _finding("S1.1")]), "more than one finding"),
    (_check([_finding("S1.2", facts=("F7",))]), "unknown fact IDs"),
    (_check([_finding("S2.1", text="That is all, goodbye.")]), "must still end with"),
    (_check([], audit=[_audit("S1.1")]), "must be audited: S2.1"),
    (_check([], audit=[_audit("S1.1"), _audit("S2.1", "imprecise")]), "S2.1 is not correct in the audit"),
    (_check([_finding("S1.2")], audit=[_audit("S1.1"), _audit("S2.1")]), "S1.2 has no claim marked"),
    (_check([], audit=[_audit("S1.1"), _audit("S2.1"), _audit("S7.7")]), "audit: no such turns"),
])
def test_factcheck_rules(answer, message):
    with pytest.raises(ValidationError, match=message):
        FactCheck.model_validate(answer, context=_check_ctx())


def test_valid_factcheck_and_attention_marks():
    assert FactCheck.model_validate(_check([_finding("S1.2")]), context=_check_ctx())
    from andsoforth.pipeline.dialogue import Turn
    from andsoforth.pipeline.factcheck import attention
    marks = attention([("S4.11", Turn(speaker="theo", text="They agree because the schedule matches.", fact_ids=[])),
                       ("S4.13", Turn(speaker="theo", text="It is optimal at every budget, always.", fact_ids=[])),
                       ("S4.14", Turn(speaker="nora", text="All three land at one half.", fact_ids=[]))])
    assert marks == {"absolute_turns": ["S4.13 (always, every)"], "cause_turns": ["S4.11 (because)"]}


def test_apply_corrections_keeps_speaker_and_recounts():
    draft = Dialogue.model_validate({"segments": [{
        "id": "S1", "part": "key_idea", "title": "T", "lead": "nora", "word_budget": 10, "words": 6,
        "turns": [{"speaker": "nora", "text": "one two three", "fact_ids": ["F1"]},
                  {"speaker": "theo", "text": "four five six", "fact_ids": []}]}]})
    check = FactCheck.model_validate(_check([_finding("S1.2", facts=("F2",))]))
    out = apply_corrections(draft, check)
    t = out.segments[0].turns[1]
    assert (t.speaker, t.text, t.fact_ids) == ("theo", "Corrected words here.", ["F2"])
    assert out.segments[0].words == 6 and out.segments[0].turns[0] == draft.segments[0].turns[0]


def test_steps_4_and_5(committed_db, episode, tmp_path):  # noqa: F811
    good = _good_replies()
    client = FakeMistralClient({"metadata": [META], "brief": [brief_dict()], "plan": [plan_dict()],
                                "dialogue": [good[k] for k in IDS]}, ocr_response=OCR)
    data = tmp_path / "data"

    def run(**kw):
        run_episode(episode, steps=default_steps(), data_dir=data, config=CONFIG, client=client,
                    engine=committed_db, say=lambda m: None, **kw)

    run(to_step=3)
    ws = Workspace(data, episode)

    # The editor: S1 and S5 kept; S3 marked keep, but the rewritten S2 ends with the speaker S3's draft
    # starts with, so S3 is rewritten anyway; S4's first rewrite is too short (length retry).
    s2 = reply(OTHER[last(good["S1"])], 330, last=first(good["S3"]))
    s3 = reply(OTHER[first(good["S3"])], 790)
    s4_short = reply(OTHER[last(s3)], 300)
    s4 = reply(OTHER[last(s3)], 450, last=OTHER[first(good["S5"])])
    s6 = reply(OTHER[last(good["S5"])], 220, last="nora", ending=f"and that's the rule, {CATCH}.")
    actions = {"S1": "keep", "S2": "rewrite", "S3": "keep", "S4": "rewrite", "S5": "keep", "S6": "rewrite"}
    client.add("editor", notes({k: v for k, v in actions.items() if k != "S6"}), notes(actions))
    client.add("rewrite", s2, s3, s4_short, s4, s6)
    run(to_step=4)

    edited = load_dialogue(ws.edited)
    by_id = {s.id: s for s in edited.segments}
    draft = {s.id: s for s in load_dialogue(ws.dialogue).segments}
    assert by_id["S1"].kept and by_id["S5"].kept and by_id["S5"].turns == draft["S5"].turns
    assert not by_id["S3"].kept and by_id["S3"].warnings[0].startswith("marked keep, but rewritten")
    assert by_id["S4"].length_retry and not by_id["S4"].warnings
    assert by_id["S6"].turns[-1].text.endswith(f"{CATCH}.")
    assert load_notes(ws.editor_notes).segments[0].action == "keep"
    assert sorted(p.name for p in ws.edited_segments_dir.iterdir()) == [f"{k}.json" for k in IDS]

    note_reqs, rewrite_reqs = client.requests_for("editor"), client.requests_for("rewrite")
    assert len(note_reqs) == 2 and len(rewrite_reqs) == 5
    assert "one entry per segment in the plan's order" in note_reqs[1].messages[-1]["content"]
    notes_user = note_reqs[0].messages[1]["content"]
    assert "Task: pass 1, the notes" in notes_user and "S2.1 " in notes_user and "<check_findings>" in notes_user
    assert "S1 72 to 92 words (draft" in notes_user  # the editor's length range, 90 to 115 %
    # notes and rewrites share their long prefix (system message and context up to the findings): prompt cache
    shared = notes_user.index("</check_findings>")
    for req in rewrite_reqs:
        assert req.messages[0]["content"] == note_reqs[0].messages[0]["content"]
        assert req.messages[1]["content"][:shared] == notes_user[:shared]
    s3_user = rewrite_reqs[1].messages[1]["content"]
    assert "Task: pass 2, rewrite segment S3" in s3_user and "[S2 problem: Part 2]" in s3_user
    assert "<notes>" in s3_user and "Short and repetitive" in s3_user
    assert "has 300 words, but its budget is 450" in rewrite_reqs[3].messages[-1]["content"]
    assert "Nora has the last turn" in rewrite_reqs[4].messages[1]["content"]
    assert "short greeting" in rewrite_reqs[0].messages[1]["content"]  # S2 follows the jingle

    # The fact check: the first answer audits too few turns -> back to the model.
    last_turn = f"S6.{len(by_id['S6'].turns)}"
    fixed_last = f"So grow both together, {CATCH}."
    with_facts = [f"{s.id}.{i}" for s in edited.segments for i, t in enumerate(s.turns, 1) if t.fact_ids]
    flagged = {"S3.2": "wrong", last_turn: "imprecise"}
    audit = [_audit(t, flagged.get(t, "correct")) for t in dict.fromkeys(with_facts + list(flagged))]
    client.add("factcheck",
               {"audit": audit[:1], "method_check": "Fine.", "findings": []},
               {"audit": audit, "method_check": "The mechanism is right; the why is clear.",
                "findings": [_finding("S3.2", text="They found the split is about even."),
                             {**_finding(last_turn, text=fixed_last), "kind": "imprecise"}]})
    run(to_step=5)
    assert "must be audited" in client.requests_for("factcheck")[1].messages[-1]["content"]

    final = load_dialogue(ws.script)
    assert final.segments[2].turns[1].text == "They found the split is about even."
    assert final.segments[2].turns[1].speaker == by_id["S3"].turns[1].speaker
    assert final.segments[-1].turns[-1].text == fixed_last
    assert len(load_factcheck(ws.factcheck).findings) == 2
    fc_user = client.requests_for("factcheck")[0].messages[1]["content"]
    assert "<paper" in fc_user and "<script>" in fc_user and "S3.2 " in fc_user
    assert f"each needs at least one audit entry: {', '.join(with_facts)}" in fc_user
    with session_scope(committed_db) as s:
        ep = s.get(Episode, episode)
        assert ep.status == "finished" and ep.finished_at is not None and ep.current_step == 5

    from andsoforth.pipeline.review import write_review

    write_review(ws)
    review = ws.review.read_text(encoding="utf-8")
    for text in ("## Script (final, step 5)", "## Fact check (step 5)", "**S3.2** (wrong)", "<sub>*corrected*</sub>",
                 f"**Audit:** {len(audit)} claims in {len(audit)} turns: {len(audit) - 2} correct, 1 imprecise, 1 wrong.",
                 "<summary>The whole audit</summary>",
                 "## Editor's notes (step 4)", "### S1 (keep)", "## Draft (dialogue, step 3)", "kept as drafted",
                 "Editor, S3: marked keep", "Code checks on the script (final, step 5",
                 # milestone 1.11: the questions quote the final script, corrections included
                 "## Questions on the script", "On the final, step 5 script",
                 "**The fact check rewrote 2 turns**"):
        assert text in review, text
    assert (review.index("## Fact check") < review.index("## Questions on the script")
            < review.index("## Script (final") < review.index("## Editor's notes")
            < review.index("## Draft") < review.index("## Plan\n"))

    # resume inside step 4: a lost segment is rewritten, the notes and other segments are kept
    for path in (ws.edited, ws.edited_segments_dir / "S6.json", ws.factcheck, ws.script):
        path.unlink()
    client.add("rewrite", s6)
    client.add("factcheck", {"audit": [_audit(t) for t in with_facts], "method_check": "Fine.", "findings": []})
    run(to_step=5)
    assert len(client.requests_for("editor")) == 2 and len(client.requests_for("rewrite")) == 6
    assert load_dialogue(ws.script).segments[2].turns[1].text == by_id["S3"].turns[1].text  # nothing corrected

    # --from-step 4 removes the notes and the rewritten segments too
    removed = reset_from(default_steps(), ws, load_settings(ws), 4)
    assert {ws.editor_notes, ws.edited_segments_dir, ws.edited, ws.factcheck, ws.script} <= set(removed)
    assert ws.dialogue.exists()


def test_a_correction_inside_a_planned_moment_is_reported_not_applied():
    """Round 0 destroyed the mini example by renumbering it. A correction that
    would remove a planned moment is held back for the owner."""
    from andsoforth.pipeline.dialogue import Dialogue, SegmentText, Turn
    from andsoforth.pipeline.factcheck import Correction, FactCheck, apply_corrections

    script = Dialogue(segments=[SegmentText(
        id="S3", part="key_idea", title="t", lead="nora", word_budget=100, words=12,
        turns=[Turn(speaker="nora", text="Say the loss were a hundred over each.", fact_ids=[]),
               Turn(speaker="theo", text="Balanced gives twenty.", fact_ids=[])])])
    held = Correction(turn="S3.1", claim="toy loss", problem="the paper's fitted loss differs; "
                      "renumbering it would remove the worked example", kind="misleading",
                      corrected_text="Say the fitted loss were four hundred over each.", fact_ids=[],
                      report_only=True)
    applied = Correction(turn="S3.2", claim="twenty", problem="arithmetic", kind="wrong",
                         corrected_text="Balanced gives twenty-one.", fact_ids=[])
    out = apply_corrections(script, FactCheck(audit=[], method_check="ok",
                                              findings=[held, applied]))
    assert out.segments[0].turns[0].text == "Say the loss were a hundred over each."   # untouched
    assert out.segments[0].turns[1].text == "Balanced gives twenty-one."               # corrected
    assert out.words == sum(len(t.text.split()) for t in out.segments[0].turns)


def test_a_missing_premise_may_not_be_merely_reported():
    from andsoforth.pipeline.factcheck import FactCheck
    bad = {"audit": [{"turn": "S3.1", "claim": "toy", "category": "example",
                      "evidence": "no premise in the script", "verdict": "misleading"}],
           "method_check": "ok",
           "findings": [{"turn": "S3.1", "claim": "toy", "problem": "no premise",
                         "kind": "premise_missing", "corrected_text": "Say the loss were one.",
                         "fact_ids": [], "report_only": True}]}
    with pytest.raises(ValidationError, match="a missing premise is fixed by saying it"):
        FactCheck.model_validate(bad, context={"turns": {"S3.1"}, "last_turn": "S9.9",
                                               "catchphrase": "and so on, and so forth",
                                               "must_audit": [], "fact_ids": set()})
