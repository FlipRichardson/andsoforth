"""Code checks on a script (SPEC 5)."""
from andsoforth.config import load_config
from andsoforth.pipeline.checks import check_script, numbers_in
from andsoforth.pipeline.dialogue import SegmentText, Turn
from andsoforth.settings import REPO_ROOT

CONFIG = load_config(REPO_ROOT / "config")
FILL = " ".join(["word"] * 25)


def seg(id_, part, lead, turns):
    ts = [Turn(speaker=sp, text=tx, fact_ids=[]) for sp, tx in turns]
    return SegmentText(id=id_, part=part, title=id_, lead=lead, word_budget=100,
                       words=sum(len(t.text.split()) for t in ts), turns=ts)


def clean_script():
    return [
        seg("S1", "cold_open", "nora", [("nora", "Okay, here is a puzzle for you."), ("theo", "Go on then."),
                                        ("nora", "Same budget, two choices.")]),
        seg("S2", "key_idea", "theo", [("theo", "Hi, this is and so on and so forth. " + FILL), ("nora", FILL), ("theo", FILL), ("nora", FILL),
                                       ("theo", FILL), ("nora", FILL), ("theo", FILL)]),
        seg("S3", "wrap_up", "nora", [("nora", "That was a good one."), ("theo", "It was."),
                                      ("nora", "And that is the rule, and so on, and so forth.")]),
    ]


def rules(findings):
    return sorted({f.rule for f in findings})


def test_clean_script_has_no_findings():
    assert check_script(clean_script(), CONFIG, signoff="nora") == []


def test_numbers_in_speech():
    assert numbers_in("Gopher had two hundred eighty billion parameters and saw three hundred billion tokens.") == [
        "two hundred eighty billion", "three hundred billion"]
    assert numbers_in("sixty-seven point six percent, up from 60.0%") == ["sixty-seven point six percent", "60.0%"]
    assert numbers_in("The one thing to remember, no one doubts it.") == []
    assert numbers_in("one point four trillion tokens") == ["one point four trillion"]
    assert numbers_in("GPT-3 and C4 are names") == []


def test_pet_phrase_must_be_the_phrase():
    s = clean_script()
    s[1].turns[1].text = "Running on empty compared to what they could have been. " + FILL
    s[1].turns[2].text = "On GPT-3 and C4, sure. " + FILL
    assert check_script(s, CONFIG, signoff="nora") == []


def test_each_rule_fires():
    s = clean_script()
    s[1].turns[0].text = "So. We delve into it... with 70 billion parameters — and (quietly) **this**."
    s[1].turns[1].text = "she laughs. Compared to what? " + FILL
    s[1].turns[2].text = "Compared to what? Two, three, four and five of them. " + " ".join(["word"] * 70)
    s[1].turns[3].text = "No, no, but listen. And so on, and so forth, that is it."
    found = check_script(s, CONFIG, signoff="nora")
    assert set(rules(found)) >= {"banned_phrase", "brackets", "dash", "digits", "ellipsis", "markdown",
                                 "numbers_per_turn", "one_word_start", "pet_phrase", "sign_off", "stage_direction",
                                 "turn_length"}
    messages: dict[tuple[str, str], list[str]] = {}    # one turn can break a rule twice
    for f in found:
        messages.setdefault((f.rule, f.where), []).append(f.message)
    assert "'Compared to what?' 2 times (S2.2, S2.3)" in messages[("pet_phrase", "episode")][0]
    assert any("Theo's phrase, said by Nora" in m for m in messages[("pet_phrase", "S2.2")])
    # S2.3 asks Theo's question and answers it in the same breath.
    assert any("is answered in the same turn ('Two, three, four and five of them." in m
               for m in messages[("pet_phrase", "S2.3")])
    assert "S2.4" in messages[("sign_off", "episode")][0]
    assert ("one_word_start", "S2.1") in messages


def test_sign_off_and_talk_share():
    """Talk share is an episode-level warning only. Leading a segment means guiding the
    conversation towards its aim, not speaking the most words (owner, 2026-12-27)."""
    s = clean_script()
    s[2].turns[-1].speaker = "theo"
    for t in s[1].turns:
        t.speaker = "nora"  # Theo leads S2 but says nothing: no longer a finding
    found = check_script(s, CONFIG, signoff="nora")
    assert ("sign_off", "S3.3") in {(f.rule, f.where) for f in found}
    talk = [f for f in found if f.rule == "talk_share"]
    assert all(f.where == "episode" for f in talk), "no per-segment talk-share rule"
    # both hosts are out of range when one of them says everything
    assert {f.message.split()[0] for f in talk} == {"Nora", "Theo"}
    assert all("of the episode" in f.message for f in talk)


def test_holding_the_floor_and_greeting():
    """A host may carry an explanation over two or three turns (SPEC, 2026-12-27); the old
    check flagged every consecutive pair, which is why nobody ever explained anything."""
    s = clean_script()
    s[1].turns[0].text = FILL
    s[1].turns[1].speaker = s[1].turns[0].speaker        # two in a row: fine
    found = {(f.rule, f.where) for f in check_script(s, CONFIG, signoff="nora")}
    assert not any(rule == "same_speaker" for rule, _ in found)
    assert ("greeting", "S2.1") in found

    s[1].turns[2].speaker = s[1].turns[0].speaker        # three: still fine
    assert not any(f.rule == "same_speaker" for f in check_script(s, CONFIG, signoff="nora"))

    s[1].turns[3].speaker = s[1].turns[0].speaker        # four in a row is a monologue
    found = {(f.rule, f.where): f.message for f in check_script(s, CONFIG, signoff="nora")}
    assert ("same_speaker", "S2.1") in found
    assert "4 turns in a row" in found[("same_speaker", "S2.1")]


def test_number_density():
    s = clean_script()
    s[1].turns[0].text = "Ten. " * 1 + "It was ten, then twenty, " + " ".join(["word"] * 10)
    s[1].turns[1].text = "thirty, forty " + " ".join(["word"] * 10)
    s[1].turns[2].text = "fifty and sixty " + " ".join(["word"] * 10)
    found = check_script(s, CONFIG, signoff="nora")
    assert any(f.rule == "numbers" and f.where == "S2" for f in found)


def test_repeated_fact_across_body_segments():
    s = clean_script()
    body2 = seg("S2b", "so_what", "nora", [("nora", FILL), ("theo", FILL)])
    s.insert(2, body2)
    s[0].turns[0].fact_ids = ["F1"]          # cold open: repeats on purpose, not counted
    s[1].turns[2].fact_ids = ["F1", "F2"]
    s[1].turns[4].fact_ids = ["F1"]          # twice in one segment is not a repetition across segments
    s[2].turns[1].fact_ids = ["F1"]
    s[3].turns[0].fact_ids = ["F2"]          # wrap-up: not counted
    found = [f for f in check_script(s, CONFIG, signoff="nora") if f.rule == "repeated_fact"]
    assert [f.message for f in found] == [
        "F1 in 2 segments (S2.3, S2.5; S2b.2): say it once and refer back elsewhere, unless this is "
        "the same idea taught in another register (image, then arithmetic, then rule)"]


def test_question_run():
    s = clean_script()
    for i in (1, 3, 5):        # Nora's turns S2.2, S2.4, S2.6 are all questions
        s[1].turns[i].text = "And what about the next one, " + FILL + "?"
    found = [f for f in check_script(s, CONFIG, signoff="nora") if f.rule == "question_run"]
    assert [(f.where, f.message) for f in found] == [
        ("S2.2", "Nora asks question after question (S2.2 onwards): an interview, not a conversation")]
    s[1].turns[3].text = FILL + "."  # a statement in between breaks the run
    assert not [f for f in check_script(s, CONFIG, signoff="nora") if f.rule == "question_run"]


def test_quantities_are_figures_not_counts():
    from andsoforth.pipeline.checks import quantities_in
    assert quantities_in("The loss has three terms and two fitted numbers.") == []
    assert quantities_in("An exponent near one half, on fifty-one of fifty-seven tasks.") == [
        "one half", "fifty-one", "fifty-seven"]
    assert quantities_in("Ten times the budget buys three times each.") == ["Ten", "three"]


def test_self_setup():
    s = clean_script()
    s[1].turns[2].text = "So the whole wrong answer came down to a schedule, " + FILL + "?"
    found = [f for f in check_script(s, CONFIG, signoff="nora") if f.rule == "self_setup"]
    assert [(f.where, f.message) for f in found] == []     # S2.2 is Nora's, S2.3 is Theo's
    s[1].turns[1] = s[1].turns[2].model_copy(update={"speaker": "theo", "text": FILL + "."})
    found = [f for f in check_script(s, CONFIG, signoff="nora") if f.rule == "self_setup"]
    assert [f.where for f in found] == ["S2.3"]
    assert found[0].message == ("Theo explains in S2.2 and then asks about it in S2.3: "
                                "the question belongs to the other host")
    # The same shape in the last turn is the handover into the next segment.
    s[1].turns = s[1].turns[:3]
    assert not [f for f in check_script(s, CONFIG, signoff="nora") if f.rule == "self_setup"]


def test_unplanned_numbers():
    s = clean_script()
    s[1].turns[0].text = "Hi, this is and so on and so forth. Ten times the budget, an exponent near one half."
    spoken = {"S2": ["ten times the budget"]}
    found = [f for f in check_script(s, CONFIG, signoff="nora", spoken=spoken)
             if f.rule == "unplanned_number"]
    assert [(f.where, f.message) for f in found] == [
        ("S2", "1 spoken as figures but not in the plan's spoken_numbers (one half): "
               "say them in words or add them to the plan")]
    # Without a plan the rule stays quiet, and a planned number is not a finding.
    assert not [f for f in check_script(s, CONFIG, signoff="nora") if f.rule == "unplanned_number"]
    spoken["S2"].append("an exponent near one half")
    assert not [f for f in check_script(s, CONFIG, signoff="nora", spoken=spoken)
                if f.rule == "unplanned_number"]


def test_numbers_joined_by_and_are_still_two_planned_numbers():
    """Round 4: the script said "zero point three four and zero point two eight",
    which the regex reads as one token, and both were planned separately."""
    s = clean_script()
    s[1].turns[0].text = ("Hi, this is and so on and so forth. The exponents are zero point three "
                          "four and zero point two eight, which are close.")
    spoken = {"S2": ["zero point three four", "zero point two eight"]}
    assert not [f for f in check_script(s, CONFIG, signoff="nora", spoken=spoken)
                if f.rule == "unplanned_number"]
    assert [f.message for f in check_script(s, CONFIG, signoff="nora",
                                            spoken={"S2": ["zero point three four"]})
            if f.rule == "unplanned_number"]


def test_one_step_of_a_worked_example_may_carry_its_numbers():
    s = clean_script()
    s[1].turns[0].text = ("Hi, this is and so on and so forth. One hundred by one hundred, each "
                          "square root is ten, so the two errors add to twenty.")
    assert [f.rule for f in check_script(s, CONFIG, signoff="nora") if f.rule == "numbers_per_turn"]
    assert not [f for f in check_script(s, CONFIG, signoff="nora", worked={"S2"})
                if f.rule == "numbers_per_turn"]


def test_a_worked_example_is_number_dense_on_purpose():
    """Round 3: the toy calculation's own results tripped two number rules."""
    s = clean_script()
    s[1].turns[0].text = ("Hi, this is and so on and so forth. Say the loss were a hundred over the "
                          "size plus a hundred over the tokens, with size times tokens fixed at a "
                          "hundred. All in on size gives one hundred two; balanced gives twenty-one.")
    spoken = {"S2": ["a hundred", "ten", "twenty"]}
    rules_hit = rules([f for f in check_script(s, CONFIG, signoff="nora", spoken=spoken)
                       if f.rule in ("unplanned_number", "numbers")])
    assert rules_hit == ["numbers", "unplanned_number"]
    assert not [f for f in check_script(s, CONFIG, signoff="nora", spoken=spoken, worked={"S2"})
                if f.rule in ("unplanned_number", "numbers")]
    # Only the segment that carries the example is exempt.
    assert rules_hit == rules([f for f in check_script(s, CONFIG, signoff="nora", spoken=spoken,
                                                       worked={"S3"})
                               if f.rule in ("unplanned_number", "numbers")])


def test_a_habit_needs_someone_to_say_it_to():
    """Round 3: Nora asked a question and answered it with her own catchphrase."""
    s = clean_script()
    s[1].turns[1].text = "So under that old rule, size was supposed to grow much faster than data?"
    s[1].turns[2].text = "No, no, but listen. " + FILL          # S2.3, after Nora's own S2.2
    s[1].turns[2].speaker = "nora"
    found = [f for f in check_script(s, CONFIG, signoff="nora")
             if f.rule in ("pet_phrase", "self_setup")]
    assert sorted((f.rule, f.where) for f in found) == [
        ("pet_phrase", "S2.3"), ("self_setup", "S2.3")]
    assert [f.message for f in found if f.rule == "self_setup"] == [
        "Nora asks in S2.2 and answers it in S2.3: the answer belongs to the other host"]
    assert any("answers Nora's own previous turn, so it challenges nobody" in f.message
               for f in found if f.rule == "pet_phrase")
    # Said to the other host it is fine.
    s[1].turns[2].speaker = "theo"
    assert not [f for f in check_script(s, CONFIG, signoff="nora")
                if f.rule == "self_setup" or "challenges nobody" in f.message]


def test_two_stock_phrases_in_a_row():
    """Round 5 opened its key-idea segment with both hosts' catchphrases, back to back."""
    s = clean_script()
    s[1].turns[1].text = "Compared to what? " + FILL
    s[1].turns[1].speaker = "theo"
    s[1].turns[2].text = "No, no, but listen. " + FILL
    s[1].turns[2].speaker = "nora"
    found = [f for f in check_script(s, CONFIG, signoff="nora") if "two habits talking" in f.message]
    assert [f.where for f in found] == ["S2.3"]
    assert found[0].message == ("'Compared to what?' in S2.2 and then 'No, no, but listen.' here: "
                                "two stock phrases in a row are two habits talking, not two people")
    s[1].turns[2].text = FILL + "."
    assert not [f for f in check_script(s, CONFIG, signoff="nora") if "two habits talking" in f.message]


def test_a_disagreement_marker_where_nothing_is_contradicted():
    """Six rounds running, the habit landed where no one was being argued with. On
    Attention it was the second turn of the episode, answering a factual setup."""
    s = clean_script()
    s[0].turns[0].text = "To translate a sentence you had to process it one word at a time."
    s[0].turns[1].text = "No, no, but listen. A paper claims attention alone is enough."
    s[0].turns[1].speaker = "nora"
    found = [f for f in check_script(s, CONFIG, signoff="nora", argues_in="S2")
             if "being contradicted here" in f.message]
    assert [f.where for f in found] == ["S1.2"]      # the cold open is not exempt
    assert found[0].message == ("'No, no, but listen.' is how Nora disagrees, but the disagreement "
                                "is planned for S2: is anything being contradicted here?")
    # In the segment the plan gives the disagreement to, it is doing its job.
    assert not [f for f in check_script(s, CONFIG, signoff="nora", argues_in="S1")
                if "being contradicted here" in f.message]
    # Without a planned disagreement the rule stays quiet.
    assert not [f for f in check_script(s, CONFIG, signoff="nora")
                if "being contradicted here" in f.message]
