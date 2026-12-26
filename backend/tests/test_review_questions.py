"""Milestone 1.11: the reading questions that quote the script itself.

They are the owner's tool for rating an episode, so each one has to name a
real place in the script (SPEC 10, milestone 1). The questions are built from
the plan's moments and the written turns, without an LLM.
"""
from andsoforth.pipeline.plan import PlanFile
from andsoforth.pipeline.review import _script_questions
from andsoforth.pipeline.workspace import Workspace, write_json
from .fixtures import plan_dict

ONE_THING = "Grow the model and the data together."


def _turn(speaker: str, text: str, facts: tuple[str, ...] = ()) -> dict:
    return {"speaker": speaker, "text": text, "fact_ids": list(facts)}


def _segment(seg_id: str, part: str, lead: str, turns: list[dict], budget: int = 300) -> dict:
    words = sum(len(t["text"].split()) for t in turns)
    return {"id": seg_id, "part": part, "title": f"Title {seg_id}", "lead": lead,
            "word_budget": budget, "words": words, "turns": turns}


def _dialogue() -> dict:
    return {"segments": [
        _segment("S1", "cold_open", "nora", [
            _turn("nora", "Here is a puzzle that cost a lot of money to notice."),
            _turn("theo", "Go on."),
        ], budget=80),
        _segment("S2", "problem", "theo", [
            _turn("theo", "Welcome to and so on and so forth. I am Theo, and that is Nora. Today: Hoffmann "
                          "and colleagues, two thousand twenty two."),
            _turn("nora", "Everyone was building bigger and bigger models."),
        ]),
        _segment("S3", "key_idea", "nora", [
            # restates the one thing to remember almost word for word
            _turn("nora", "You have to grow the model and the data together, in step.", ("F1",)),
            _turn("theo", "Say that with numbers."),
            _turn("nora", "Take a budget. Double it, and you want twice the parameters and twice the tokens, "
                          "which is the whole finding in one line and the reason the old runs were so far off "
                          "the mark that nobody noticed for years, which still surprises me every time.", ("F5",)),
        ], budget=790),
        _segment("S4", "does_it_work", "theo", [
            _turn("theo", "One run per size is not enough to call it.", ("F4",)),
            _turn("nora", "Three approaches agree, though.", ("F6",)),
        ], budget=450),
        _segment("S6", "wrap_up", "theo", [
            _turn("theo", "So: the model and the data have to grow together."),
            _turn("nora", "And then it is scaling laws, and so on, and so forth."),
        ], budget=220),
    ]}


def _workspace(tmp_path, *, factcheck: list[dict] | None = None) -> Workspace:
    ws = Workspace(tmp_path, "20261227-test-0001")
    ws.root.mkdir(parents=True)
    write_json(ws.plan, PlanFile(**plan_dict(), signoff_by="nora", target_words=2250).model_dump())
    write_json(ws.dialogue, _dialogue())
    if factcheck is not None:
        write_json(ws.factcheck, {"method_check": "fine", "audit": [], "findings": factcheck})
    return ws


def test_questions_quote_the_script(tmp_path):
    text = "\n".join(_script_questions(_workspace(tmp_path)))

    assert "## Questions on the script" in text
    assert "On the dialogue, step 3 script" in text

    # the one thing to remember: where it is actually restated, so repetition is visible
    assert f"*{ONE_THING}*" in text
    assert "Restated in S3 (S3.1); S6 (S6.1)" in text
    assert "four places only" in text

    # the cold open is quoted in full, with its planned type
    assert "> **Nora** (S1.1): Here is a puzzle that cost a lot of money to notice." in text
    assert "> **Theo** (S1.2): Go on." in text
    assert "type *surprising result*" in text

    # the greeting is the first turn of the first segment after the cold open
    assert "**Greeting.**" in text
    assert "> **Theo** (S2.1): Welcome to and so on and so forth. I am Theo, and that is Nora." in text

    # one question per planned moment kind, naming the segment it was planned for
    assert "**Prediction** (S2: prediction here)" in text
    assert "**Analogy breaks** (S3: analogy_breaks here)" in text
    assert "**Mini example** (S3: mini_example here)" in text
    assert "**Interim summary** (S3: interim_summary here)" in text

    # the disagreement is quoted from the plan
    assert "Is one run per size enough?" in text

    # each host's longest turn, for the two-voices question
    assert "**Two voices.**" in text
    assert "> **Nora** (S3.3): Take a budget." in text
    assert "> **Theo** (S2.1):" in text

    # the sign-off turn, with the host the plan picked
    assert "**Sign-off** (Nora has it this episode)" in text
    assert "> **Nora** (S6.2): And then it is scaling laws, and so on, and so forth." in text

    # nothing about corrections while there is no fact check
    assert "rewrote" not in text


def test_corrections_flag_the_moments_they_touch(tmp_path):
    findings = [{"turn": "S3.3", "claim": "c", "problem": "p", "kind": "misleading",
                 "corrected_text": "Corrected.", "fact_ids": ["F5"]}]
    text = "\n".join(_script_questions(_workspace(tmp_path, factcheck=findings)))

    # S3 carries the analogy break, the mini example and the interim summary
    assert text.count("The fact check rewrote S3.3 in that segment") == 3
    assert "a correction patches one turn without seeing the moment" in text
    # the prediction sits in S2, which was not touched
    prediction = text[text.index("**Prediction**"):text.index("**Analogy breaks**")]
    assert "fact check rewrote" not in prediction
    # and the episode-level question about the corrections themselves
    assert "**The fact check rewrote 1 turns** (S3.3)" in text


def test_quotes_indent_under_two_digit_markers(tmp_path):
    """A quote under item 10 needs four spaces, or the blockquote falls out of the list."""
    lines = _script_questions(_workspace(tmp_path))
    numbered = {line.split(".")[0]: line for line in lines if line[:1].isdigit()}
    assert "10" in numbered, "this fixture should produce at least ten questions"
    for i, line in enumerate(lines):
        if line.startswith("10. "):
            quote = next(q for q in lines[i + 1:] if q.strip().startswith(">"))
            assert quote.startswith("    >"), quote
            break


def test_no_questions_without_a_script(tmp_path):
    ws = Workspace(tmp_path, "20261227-test-0002")
    ws.root.mkdir(parents=True)
    write_json(ws.plan, PlanFile(**plan_dict(), signoff_by="nora", target_words=2250).model_dump())
    assert _script_questions(ws) == []
