"""review.md: a readable view of an episode for the owner (CLAUDE.md: the
owner judges content). Built from whatever outputs exist, without an LLM,
after every run. Sections are added as later steps exist.

Order: what needs attention first (warnings, computed checks, questions
that quote the plan's own choices and, once a script exists, the script's
own lines), then the plan with the fact texts next to each key point, then
the brief as reference. Version 2 after the review
of the first Chinchilla run: v1 put the brief first, showed only fact IDs
in the plan, and asked generic questions.

The script shown is the furthest one reached: the final script (step 5),
else the edited one (step 4), else the draft (step 3). With an edited
script, the fact-check report and the editor's notes follow, and the draft
is kept in a folded section for comparison.
"""
import re

from ..config import get_config
from .brief import Brief, Fact, load_brief
from .checks import as_number, check_script, numbers_in
from .dialogue import Dialogue, load_dialogue
from .editor import load_notes
from .factcheck import load_factcheck
from .plan import MOMENTS, PlanFile, load_plan
from .runner import load_settings
from .workspace import Workspace, read_json, write_text

MAX_NUMBERS = 4          # numerals in a segment's key points before we flag it (the plan prompt asks for about three)
MAX_FACT_SEGMENTS = 2    # a fact in two body segments is probably said twice (plan 2.1 run: Kaplan in S2 and S4)
PART_DEVIATION = 0.3     # flag a part whose words differ from its share by more than this (relative) ...
PART_DEVIATION_WORDS = 60  # ... and by more than this many words

# 4.41×10^24, 67.5%, 1,400, 70B: one number each (a rough count; spelled-out numbers are not counted)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*(?:\s*[×x]\s*10\^?\s*\d+)?")


def _facts(ids: list[str]) -> str:
    return f" ({', '.join(ids)})" if ids else ""


def _briefs(ws: Workspace) -> dict[int, Brief]:
    return {n: load_brief(ws.brief(n)) for n in load_settings(ws).source_numbers if ws.brief(n).exists()}


def _fact_index(briefs: dict[int, Brief]) -> dict[str, Fact]:
    index: dict[str, Fact] = {}
    for b in briefs.values():
        for f in b.facts:
            index.setdefault(f.id, f)
    return index


def _header(ws: Workspace) -> list[str]:
    s = load_settings(ws)
    out = [f"# Review: {ws.id}", ""]
    out.append(f"Profile **{s.profile}**, {s.minutes} min, listener {s.listener}, banter {s.banter}, "
               f"cold open {'on' if s.cold_open else 'off'}, cast {s.cast}.")
    if s.director_note:
        out.append(f"Director's note: *{s.director_note}*")
    out.append("")
    if ws.meta.exists():
        for m in read_json(ws.meta)["sources"]:
            authors = ", ".join(m.get("authors") or [])
            if len(m.get("authors") or []) > 6:
                authors = ", ".join(m["authors"][:6]) + f" and {len(m['authors']) - 6} more"
            out.append(f"**Source {m['n']}:** {m.get('title')} ({m.get('year') or 'year unknown'}). {authors}. "
                       f"{m.get('url') or ''}")
            out.append(f"OCR: {m['pages']} pages; main text {m['chars']['main']:,} characters, "
                       f"appendix {m['chars']['appendix']:,}, references {m['chars']['references']:,}.")
            out.append("")
    return out


def _warnings(ws: Workspace) -> list[str]:
    warnings = []
    if ws.meta.exists():
        for m in read_json(ws.meta)["sources"]:
            warnings += [f"Step 0, source {m['n']}: {w}" for w in m.get("warnings", [])]
    if ws.plan.exists():
        warnings += [f"Plan: {w}" for w in load_plan(ws.plan).warnings]
    if ws.dialogue.exists():
        warnings += [f"Dialogue, {s.id}: {w}" for s in load_dialogue(ws.dialogue).segments for w in s.warnings]
    if ws.edited.exists():
        warnings += [f"Editor, {s.id}: {w}" for s in load_dialogue(ws.edited).segments for w in s.warnings]
    if not warnings:
        return []
    return ["## Warnings", ""] + [f"- {w}" for w in warnings] + [""]


# --- checks: computed from the plan and the briefs, no LLM -----------------------

def part_words(ws: Workspace, plan: PlanFile) -> list[tuple[str, int, int]]:
    """(part, planned words from the profile's share, words in the plan) per arc part."""
    s = load_settings(ws)
    arc = {k: v for k, v in s.arc.items() if s.cold_open or k != "cold_open"}
    total_share = sum(arc.values())
    return [(part, round(share / total_share * plan.target_words),
             sum(seg.word_budget for seg in plan.segments if seg.part == part))
            for part, share in arc.items()]


def unsayable_examples(plan: PlanFile) -> list[str]:
    """Round 2: the plan's toy calculation was in no spoken_numbers, so the writer
    was not allowed to say any of it and kept only the conclusion. A guess (words
    against digits), so it is a finding and never blocks the run."""
    found = []
    for seg in plan.segments:
        example = next((m for m in seg.moments if m.kind == "mini_example"), None)
        if example is None:
            continue
        spoken = _values(seg.spoken_numbers)
        in_example = _values([example.description])
        if in_example and not (set(spoken) & set(in_example)):
            said = [in_example[v] for v in sorted(in_example)]
            found.append(f"{seg.id} works an example with {', '.join(said)}, and its spoken_numbers "
                         f"name none of them: can the writer say the arithmetic out loud?")
    return found


def spent_prediction(plan: PlanFile) -> list[str]:
    """Round 3: the cold open gave the numbers the prediction moment later asks the
    listener to guess, so the gut call had nothing left to reveal and the host who
    guessed wrong had been in the cold open himself."""
    cold = [s for s in plan.segments if s.part == "cold_open"]
    spent = {n.lower() for s in cold for e in s.spoken_numbers for n in numbers_in(e)}
    if not spent:
        return []
    found = []
    for seg in plan.segments:
        for m in seg.moments:
            if m.kind != "prediction":
                continue
            given = sorted(spent & {n.lower() for n in numbers_in(m.description)})
            if given:
                found.append(f"the cold open already says {', '.join(given)}, which {seg.id}'s "
                             f"prediction asks the listener to guess: the reveal is spent")
    return found


def _values(texts: list[str]) -> dict[float, str]:
    """Every number in these texts, by value, each keeping the wording it was written
    in. The plan writes digits and a spoken_numbers list writes words, so comparing
    them as strings never matched; the message still has to be readable."""
    out: dict[float, str] = {}
    for text in texts:
        for n in numbers_in(text):
            for part in n.split(" and "):
                v = as_number(part)
                if v is not None:
                    out.setdefault(v, part.strip())
    return out


def _is_year(v: float) -> bool:
    return v == int(v) and 1900 <= v <= 2099


def unspoken_baseline(plan: PlanFile) -> list[str]:
    """Round 4: the episode turned on being "smaller than Gopher" and never said how
    big Gopher is, so its payoff compared to a number the listener was never given.
    A figure a planned moment argues against has to be spoken somewhere."""
    spoken = _values([e for s in plan.segments for e in s.spoken_numbers])
    found = []
    for seg in plan.segments:
        for m in seg.moments:
            if m.kind != "prediction":    # a hook's numbers are atmosphere, not a baseline
                continue
            against = _values([m.description])
            missing = [against[v] for v in sorted(against)
                       if v not in spoken and not _is_year(v)]
            if missing:
                found.append(f"{seg.id}'s {m.kind} compares against {', '.join(missing)}, which no "
                             f"segment speaks: the listener never hears the number it is measured against")
    return found


def plan_checks(ws: Workspace, plan: PlanFile, briefs: dict[int, Brief]) -> list[str]:
    """Findings worth a look; none of them blocks the run."""
    found = []
    used: dict[str, list[str]] = {}   # fact -> segments, all segments
    body: dict[str, list[str]] = {}   # the same without cold open and wrap-up, which repeat on purpose
    for seg in plan.segments:
        for fid in sorted({f for kp in seg.key_points for f in kp.fact_ids}):
            used.setdefault(fid, []).append(seg.id)
            if seg.part not in ("cold_open", "wrap_up"):
                body.setdefault(fid, []).append(seg.id)

    found += unsayable_examples(plan)
    found += spent_prediction(plan) + unspoken_baseline(plan)

    for n, b in briefs.items():
        unused = [fid for fid in b.key_result_ids if fid not in used]
        if unused:
            label = f"source {n}: " if len(briefs) > 1 else ""
            found.append(f"Key results not used in any segment: {label}"
                         + "; ".join(f"{fid} ({b.fact(fid).statement})" for fid in unused))
    for fid, segs in sorted(body.items(), key=lambda kv: int(kv[0][1:]) if kv[0][1:].isdigit() else 0):
        if len(segs) >= MAX_FACT_SEGMENTS:
            found.append(f"{fid} is used in {len(segs)} segments between cold open and wrap-up "
                         f"({', '.join(segs)}): is it said more than once?")
    for seg in plan.segments:
        # Key points may cite any figure, and spoken_numbers (plan 2.3) says which are said out loud.
        # Both are worth seeing: a key point stuffed with figures is where they spill into the script.
        numbers = {m.group().replace(" ", "") for kp in seg.key_points for m in NUMBER.finditer(kp.text)}
        if len(numbers) > MAX_NUMBERS:
            spoken = (f" The plan speaks only: {'; '.join(seg.spoken_numbers)}."
                      if seg.spoken_numbers else " The plan names none as spoken.")
            found.append(f"{seg.id} has {len(numbers)} numbers in its key points ({', '.join(sorted(numbers))}); "
                         f"by ear, about three per segment is the limit.{spoken}")
    for seg in plan.segments:
        if seg.part not in ("cold_open", "wrap_up") and not seg.moments:
            found.append(f"{seg.id} ({seg.word_budget} words) has no planned moment: is it a dry stretch?")
    for part, planned, actual in part_words(ws, plan):
        if planned and abs(actual - planned) > max(PART_DEVIATION * planned, PART_DEVIATION_WORDS):
            found.append(f"Part {part} has {actual} words; its share in the profile is about {planned}.")
    return found


def _checks(ws: Workspace) -> list[str]:
    if not ws.plan.exists():
        return []
    plan = load_plan(ws.plan)
    found = plan_checks(ws, plan, _briefs(ws))
    out = ["## Plan checks", "", "*Computed from the plan and the brief, without an LLM.*", ""]
    out += [f"- {c}" for c in found] if found else ["- Nothing found."]
    return out + [""]


# --- questions -------------------------------------------------------------------

def _moments(plan: PlanFile, kind: str) -> list[str]:
    return [f"{s.id}: {m.description}" for s in plan.segments for m in s.moments if m.kind == kind]


def _questions(ws: Workspace) -> list[str]:
    """Reading questions for the owner, quoting what was decided, for the furthest step reached."""
    if ws.plan.exists():
        p = load_plan(ws.plan)
        key = [s for s in p.segments if s.part == "key_idea"]
        key_words = sum(s.word_budget for s in key)
        qs = [
            f"One thing to remember: *{p.one_thing_to_remember}* Is that the paper's key message, "
            f"in words a listener could repeat?",
            f"The key idea gets {', '.join(s.id for s in key)} ({key_words} words). Is the mechanism explained "
            f"once, by the clearest route, and does it say *why* it works?",
        ]
        if prediction := _moments(p, "prediction"):
            qs.append(f"Prediction ({'; '.join(prediction)}). Can a listener guess this by gut feeling, "
                      f"and is the answer a surprise?")
        if analogy := _moments(p, "analogy"):
            breaks = "; ".join(_moments(p, "analogy_breaks")) or "not planned"
            qs.append(f"Analogy ({'; '.join(analogy)}). Breaks ({breaks}). "
                      f"Does the break teach something about the method?")
        if example := _moments(p, "mini_example"):
            qs.append(f"Mini example ({'; '.join(example)}). Can you follow it by ear, "
                      f"and does it show the mechanism?")
        qs.append(f"Disagreement: *{p.disagreement}* Could a fair reader land on either side?")
        light = _moments(p, "light_moment")
        if light:
            qs.append(f"Light moments ({'; '.join(light)}). Are they factually right, and do they come from "
                      f"the content?")
        qs.append(f"Title: *{p.episode_title}*. Would you click on it?")
    elif any(ws.brief(n).exists() for n in load_settings(ws).source_numbers):
        qs = ["Is the method explained thoroughly enough to rebuild it in your head?",
              "Is the one thing to remember the right one?", "Is anything important missing?"]
    else:
        return []
    return ["## Questions for the owner", ""] + [f"{i}. {q}" for i, q in enumerate(qs, 1)] + [""]


# --- questions on the script -------------------------------------------------------

RESTATES = 0.55   # share of the one thing's content words in a turn that counts as restating it
QUOTE_WORDS = 55  # longer quotes are cut; the whole turn is in the script below

_FILLER = frozenset(
    "a an and are as at be been but by can did do does for from get got had has have her him his how "
    "into its just like more much my not now of off on only or our out she some than that the their "
    "them then there these they this too was way were what when where which who why will with would "
    "you your".split()
)


def _content_words(text: str) -> set[str]:
    return {w for w in re.sub(r"[^a-z]+", " ", text.lower()).split() if len(w) > 2 and w not in _FILLER}


def _restating(d: Dialogue, sentence: str) -> dict[str, list[str]]:
    """Turn addresses per segment whose wording restates the sentence, as a share of its content words."""
    target = _content_words(sentence)
    if not target:
        return {}
    found: dict[str, list[str]] = {}
    for seg in d.segments:
        for i, t in enumerate(seg.turns, 1):
            if len(target & _content_words(t.text)) / len(target) >= RESTATES:
                found.setdefault(seg.id, []).append(f"{seg.id}.{i}")
    return found


def _quote(turn, address: str) -> str:
    words = turn.text.split()
    text = " ".join(words[:QUOTE_WORDS]) + (" [...]" if len(words) > QUOTE_WORDS else "")
    return f"> **{turn.speaker.title()}** ({address}): {text}"


def _moment_questions(p: PlanFile, corrected: set[str]) -> list[tuple[str, list[str]]]:
    """One question per planned moment kind, naming the turns a correction touched in its segment."""
    asks = (("prediction", "Does a host commit to a guess in their own words before the reveal?"),
            ("analogy_breaks", "Does the break still teach something about the method?"),
            ("mini_example", "Can you follow the arithmetic by ear, and does it hold against the best "
                             "alternative rather than a straw man?"),
            ("interim_summary", "Does it come after the hardest part, and would it catch up a listener "
                                "who drifted off?"))
    out = []
    for kind, ask in asks:
        planned = [(seg.id, m.description) for seg in p.segments for m in seg.moments if m.kind == kind]
        if not planned:
            continue
        hit = sorted({a for seg_id, _ in planned for a in corrected if a.startswith(f"{seg_id}.")})
        note = (f" The fact check rewrote {', '.join(hit)} in that segment, and a correction patches one turn "
                f"without seeing the moment, so check this one first." if hit else "")
        where = "; ".join(f"{seg_id}: {desc}" for seg_id, desc in planned)
        out.append((f"**{kind.replace('_', ' ').capitalize()}** ({where}). {ask}{note}", []))
    return out


def _script_questions(ws: Workspace) -> list[str]:
    """Reading questions on the script, each quoting the place it asks about (milestone 1.11)."""
    if not ws.dialogue.exists() or not ws.plan.exists():
        return []
    label, d = _furthest(ws)
    p = load_plan(ws.plan)
    corrected = {c.turn for c in load_factcheck(ws.factcheck).findings} if ws.factcheck.exists() else set()
    qs: list[tuple[str, list[str]]] = []

    said = _restating(d, p.one_thing_to_remember)
    where = ("; ".join(f"{seg_id} ({', '.join(a)})" for seg_id, a in said.items())
             if said else "nowhere in these words")
    qs.append((f"**The one thing to remember:** *{p.one_thing_to_remember}* Restated in {where}. It belongs in "
               f"four places only: hinted in the cold open, worked out in the key idea, the interim summary, "
               f"and once more in the wrap-up in different words. Is it anywhere else?", []))

    cold = next((seg for seg in d.segments if seg.part == "cold_open"), None)
    if cold:
        qs.append((f"**Cold open** ({cold.words} words, type *{p.cold_open_type}*). Does it make you curious "
                   f"without giving the answer away?",
                   [_quote(t, f"{cold.id}.{i}") for i, t in enumerate(cold.turns, 1)]))

    body = [seg for seg in d.segments if seg.part != "cold_open"]
    if body:
        qs.append(("**Greeting.** Does it introduce the paper by ear: what it is about, the first author and "
                   "colleagues, the year?", [_quote(body[0].turns[0], f"{body[0].id}.1")]))

    qs += _moment_questions(p, corrected)
    qs.append((f"**Disagreement:** *{p.disagreement}* In the script, is it argued on both sides, or does one "
               f"host give in after a turn?", []))

    longest: dict[str, tuple[int, str, object]] = {}
    for seg in d.segments:
        for i, t in enumerate(seg.turns, 1):
            if len(t.text.split()) > longest.get(t.speaker, (0,))[0]:
                longest[t.speaker] = (len(t.text.split()), f"{seg.id}.{i}", t)
    if len(longest) > 1:
        qs.append(("**Two voices.** These are each host's longest turn. With the names removed, could you tell "
                   "who is speaking?", [_quote(t, a) for _, a, t in (longest[k] for k in sorted(longest))]))

    if corrected:
        qs.append((f"**The fact check rewrote {len(corrected)} turns** ({', '.join(sorted(corrected))}), each one "
                   f"on its own. Do they still answer what the turn before them asked?", []))

    last = d.segments[-1]
    qs.append((f"**Sign-off** ({p.signoff_by.capitalize()} has it this episode). Is the catchphrase worked into "
               f"the sentence rather than tacked on?",
               [_quote(last.turns[-1], f"{last.id}.{len(last.turns)}")]))

    out = ["## Questions on the script", "",
           f"*On the {label} script. Each question quotes the place it asks about; the whole script is below.*", ""]
    for i, (question, quotes) in enumerate(qs, 1):
        marker = f"{i}. "
        out.append(f"{marker}{question}")
        for quote in quotes:  # continuation lines line up under the text, not the marker ("10. " is four wide)
            out += ["", " " * len(marker) + quote]
        out.append("")
    return out


# --- script, plan and brief ---

def _furthest(ws: Workspace) -> tuple[str, Dialogue] | None:
    """The furthest script reached, with a label for headings."""
    for path, label in ((ws.script, "final, step 5"), (ws.edited, "edited, step 4"), (ws.dialogue, "dialogue, step 3")):
        if path.exists():
            return label, load_dialogue(path)
    return None


def _script_checks(ws: Workspace) -> list[str]:
    """The code checks (SPEC 5) on the furthest script, grouped by rule."""
    label, d = _furthest(ws)
    plan = load_plan(ws.plan)
    found = check_script(d.segments, get_config(), signoff=plan.signoff_by,
                         spoken={s.id: s.spoken_numbers for s in plan.segments},
                         argues_in=next((s.id for s in plan.segments
                                          for m in s.moments if m.kind == "disagreement"), None),
                         worked={s.id for s in plan.segments
                                 if any(m.kind == "mini_example" for m in s.moments)})
    note = ("The editor (step 4) gets these as input." if label.startswith("dialogue")
            else "What is left after the editor; step 6 handles some of it (numbers, long turns).")
    out = ["## Script checks", "", f"*Code checks on the script ({label}, SPEC 5), without an LLM. Turns are "
                                   f"addressed as S3.4 (segment S3, fourth turn). {note}*", ""]
    if not found:
        return out + ["- Nothing found.", ""]
    by_rule: dict[str, list[str]] = {}
    for f in found:
        by_rule.setdefault(f.rule, []).append(f"{f.where}: {f.message}" if f.where != "episode" else f.message)
    for rule, items in by_rule.items():
        out.append(f"- **{rule}** ({len(items)}): " + "; ".join(items[:12])
                   + (f"; and {len(items) - 12} more" if len(items) > 12 else ""))
    return out + [""]


def _factcheck(ws: Workspace) -> list[str]:
    if not ws.factcheck.exists():
        return []
    fc = load_factcheck(ws.factcheck)
    out = ["## Fact check (step 5)", "", f"**Method.** {fc.method_check}", ""]
    if fc.audit:
        verdicts: dict[str, int] = {}
        for a in fc.audit:
            verdicts[a.verdict] = verdicts.get(a.verdict, 0) + 1
        out += [f"**Audit:** {len(fc.audit)} claims in {len({a.turn for a in fc.audit})} turns: "
                + ", ".join(f"{n} {v}" for v, n in sorted(verdicts.items())) + ".", ""]
    if not fc.findings:
        out += ["No findings: nothing was corrected.", ""]
    else:
        held = [c for c in fc.findings if c.report_only]
        applied = len(fc.findings) - len(held)
        out += [f"{len(fc.findings)} findings, {applied} applied to the final script"
                + (f", {len(held)} reported only" if held else "") + ":", ""]
        for c in fc.findings:
            flag = ", REPORTED, NOT APPLIED" if c.report_only else ""
            out += [f"- **{c.turn}** ({c.kind}{flag}): {c.claim}", f"  - *Problem:* {c.problem}",
                    f"  - *{'Suggested' if c.report_only else 'Now'}:* "
                    f"{c.corrected_text}{_facts(c.fact_ids)}"]
        out.append("")
        if held:
            out += ["Applying these would have removed a planned moment, so the turns stand as "
                    "written and the decision is the owner's: "
                    + ", ".join(c.turn for c in held) + ".", ""]
    if fc.audit:
        out += ["<details><summary>The whole audit</summary>", "", "| Turn | Claim | Category | Verdict | Evidence |",
                "|---|---|---|---|---|"]
        out += [f"| {a.turn} | {_cell(a.claim)} | {a.category} | {a.verdict} | {_cell(a.evidence)} |" for a in fc.audit]
        out += ["", "</details>", ""]
    return out


def _cell(text: str) -> str:
    return text.replace("|", "/").replace("\n", " ")


def _editor_notes(ws: Workspace) -> list[str]:
    if not ws.editor_notes.exists():
        return []
    notes = load_notes(ws.editor_notes)
    out = ["## Editor's notes (step 4)", "", "*The editor's notes on the draft, the basis of its rewrite.*", "",
           notes.overall, ""]
    for n in notes.segments:
        out += [f"### {n.id} ({n.action})", ""]
        for label, items in (("Cut", n.cut), ("Add", n.add), ("Restyle", n.restyle), ("Keep", n.keep)):
            out += [f"- **{label}:** {item}" for item in items]
        out.append("")
    return out


def _turns(d: Dialogue, corrected: set[str] = frozenset()) -> list[str]:
    out = []
    for s in d.segments:
        extra = ", after a length retry" if s.length_retry else ""
        extra += ", kept as drafted" if s.kept else ""
        out += [f"### {s.id} {s.title} ({s.part}, lead {s.lead.title()}, {s.words} of {s.word_budget} words{extra})",
                ""]
        for i, t in enumerate(s.turns, 1):
            facts = f" <sub>{', '.join(t.fact_ids)}</sub>" if t.fact_ids else ""
            mark = " <sub>*corrected*</sub>" if f"{s.id}.{i}" in corrected else ""
            out += [f"**{t.speaker.title()}:** {t.text}{facts}{mark}", ""]
    return out


def _script(ws: Workspace) -> list[str]:
    label, d = _furthest(ws)
    budget = sum(s.word_budget for s in d.segments)
    corrected = {c.turn for c in load_factcheck(ws.factcheck).findings} if ws.factcheck.exists() else set()
    out = [f"## Script ({label})", "",
           f"{d.words} words, about {d.words / 150:.1f} minutes (plan: {budget} words). "
           f"Fact IDs after each turn are the facts it relies on (see the brief below)."
           + (" Turns marked *corrected* were changed by the fact check." if corrected else ""), ""]
    return out + _turns(d, corrected)


def _draft(ws: Workspace) -> list[str]:
    """The step 3 draft, folded, when a later script exists."""
    if not ws.edited.exists():
        return []
    d = load_dialogue(ws.dialogue)
    return (["## Draft (dialogue, step 3)", "", f"<details><summary>The draft before the editor: {d.words} words"
             f"</summary>", ""] + _turns(d) + ["</details>", ""])


# --- plan and brief ----------------------------------------------------------------

def _plan(ws: Workspace, facts: dict[str, Fact]) -> list[str]:
    p = load_plan(ws.plan)
    total = sum(s.word_budget for s in p.segments)
    out = ["## Plan", "",
           f"**Episode title:** {p.episode_title}", "",
           f"**The one thing to remember:** {p.one_thing_to_remember}", "",
           f"**Cold open:** {p.cold_open_type or 'none'}. **Sign-off:** {p.signoff_by.title()}. "
           f"**Length:** {total} words, about {total / 150:.1f} minutes (target {p.target_words}).", "",
           f"**Disagreement:** {p.disagreement}", "",
           "| # | Part | Layer | Title | Lead | Words | Moments |", "|---|---|---|---|---|---|---|"]
    for s in p.segments:
        moments = ", ".join(m.kind for m in s.moments) or "-"
        out.append(f"| {s.id} | {s.part} | {s.layer or '-'} | {s.title} | {s.lead.title()} | "
                   f"{s.word_budget} | {moments} |")
    out += ["", "| Part | Profile share | Plan |", "|---|---|---|"]
    out += [f"| {part} | {planned} | {actual} |" for part, planned, actual in part_words(ws, p)]
    out.append("")
    for s in p.segments:
        layer = f", {s.layer}" if s.layer else ""
        out += [f"### {s.id} {s.title} ({s.part}{layer}, {s.lead.title()}, {s.word_budget} words)", "",
                f"*Goal:* {s.goal}", ""]
        if s.spoken_numbers:
            out += [f"*Numbers the listener hears:* {'; '.join(s.spoken_numbers)}", ""]
        for kp in s.key_points:
            out.append(f"- {kp.text}{_facts(kp.fact_ids)}")
            for fid in kp.fact_ids:
                f = facts.get(fid)
                out.append(f"  - {fid}: {f.statement} *({f.location})*" if f else f"  - {fid}: (not in the brief)")
        if s.moments:
            out.append("")
            out += [f"- **{m.kind}**: {m.description}" for m in s.moments]
        if s.source_refs:
            out += ["", f"*Sources:* {'; '.join(s.source_refs)}"]
        out.append("")
    return out


def _brief(n: int, b: Brief) -> list[str]:
    out = [f"## Brief (source {n})", "",
           f"**Research question.** {b.research_question}", "",
           f"**Why it matters.** {b.why_it_matters}", "",
           f"**The one thing to remember.** {b.one_thing_to_remember}", "",
           "### Method", ""]
    for label, part in (("Intuition", b.method.intuition), ("How it works", b.method.how_it_works),
                        ("Why it works", b.method.why_it_works), ("What is new", b.method.whats_new)):
        out += [f"**{label}.** {part.text}{_facts(part.fact_ids)}", ""]
    out += ["### Key results", ""]
    for fid in b.key_result_ids:
        f = b.fact(fid)
        out.append(f"- **{fid}** {f.statement} *({f.location})*")
    for title, points in (("Weaknesses", b.weaknesses), ("Surprises", b.surprises),
                          ("From the appendix", b.appendix_highlights)):
        out += ["", f"### {title}", ""] + [f"- {p.text}{_facts(p.fact_ids)}" for p in points]
    out += ["", "### Terms", ""] + [f"- **{t.term}**: {t.explanation}" for t in b.terms]
    out += ["", "### Analogies", ""] + [f"- {a.analogy} *Maps:* {a.maps} *Breaks:* {a.breaks_where}"
                                        for a in b.analogies]
    out += ["", "### Prior work", ""] + [f"- {w.work}: {w.relation}" for w in b.prior_work]
    out += ["", "### Open questions", ""] + [f"- {q}" for q in b.open_questions]
    out += ["", f"<details><summary>All {len(b.facts)} facts</summary>", ""]
    out += [f"- **{f.id}** [{f.kind}, {f.part}] {f.statement} *({f.location})*" for f in b.facts]
    out += ["", "</details>", ""]
    return out


def write_review(ws: Workspace) -> None:
    briefs = _briefs(ws)
    lines = _header(ws) + _warnings(ws)
    if ws.dialogue.exists():
        lines += _script_checks(ws) + _factcheck(ws)
    lines += _checks(ws) + _questions(ws) + _script_questions(ws)
    if ws.dialogue.exists():
        lines += _script(ws) + _editor_notes(ws) + _draft(ws)
    if ws.plan.exists():
        lines += _plan(ws, _fact_index(briefs))
    for n, b in briefs.items():
        lines += _brief(n, b)
    write_text(ws.review, "\n".join(lines).rstrip() + "\n")


__all__ = ["MOMENTS", "part_words", "plan_checks", "spent_prediction", "unsayable_examples", "unspoken_baseline", "write_review"]
