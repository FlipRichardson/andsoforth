"""Step 5: fact check with corrections (SPEC 4, step 5). Temperature 0.

One call with the paper (main text and appendix), the brief and the edited
script with turn addresses (S3.4) and fact IDs. The result has three
parts, in this order:
- audit: every claim about the paper, turn by turn, with its evidence and
  a verdict. Every turn with fact IDs must be audited (checked in code), so
  the model cannot stop after a general impression. Version 1 had no audit
  and returned no findings on a script with three known errors.
- method_check: is the method described correctly and completely?
- findings: one per turn with a claim that is not "correct", with the
  corrected text of the whole turn, applied in code: the turn's text and
  fact IDs are replaced, the speaker stays. Corrections are local, so a
  list is the right form here (unlike the editor, step 4).

Code also marks turns for special attention in the prompt: absolute words
("every", "always", "strictly") to check against the paper's caveats, and
stated causes ("because", "that is why") to check against the paper's
reasons.

Hard rules (validation error -> back to the model): audited and corrected
turns exist, every turn with fact IDs is audited, a finding for exactly the
turns with a claim that is not correct, at most one finding per turn, fact
IDs from the brief, a correction of the last turn still ends with the
catchphrase.

Output: 05_factcheck.json (the report), 05_script.json (the final script,
Dialogue format).
"""
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from ..llm import chat_json, dumps
from ..prompting import render
from .brief import load_brief
from .dialogue import (
    Dialogue,
    Turn,
    count_words,
    ends_with_catchphrase,
    host_names,
    load_dialogue,
    numbered_script,
    paper_context,
    show_context,
)
from .plan import load_plan
from .runner import RunContext
from .workspace import read_json, write_json


Verdict = Literal["correct", "wrong", "misleading", "imprecise", "unsupported"]
ABSOLUTE = re.compile(r"\b(?:every|always|never|uniformly|strictly|everywhere|everything|proves?|proven|guarantees?|"
                      r"without exception|in all cases|any (?:budget|scale|size))\b", re.IGNORECASE)
CAUSE = re.compile(r"\b(?:because|that is why|that's why|which is why|the reason|due to|thanks to|caused? by)\b",
                   re.IGNORECASE)


class ClaimCheck(BaseModel):
    turn: str = Field(description="The turn's address, e.g. S3.4")
    claim: str = Field(description="One claim the turn makes about the paper, in a few words")
    category: Literal["number", "result", "method", "cause", "generalisation", "example", "term", "attribution",
                      "other"]
    evidence: str = Field(description="Where the paper supports or contradicts it (section, table, page), or the "
                                      "arithmetic, worked out")
    verdict: Verdict


class Correction(BaseModel):
    turn: str = Field(description="The turn's address, e.g. S3.4")
    claim: str = Field(description="What the turn claims, quoted or summarised")
    problem: str = Field(description="What is wrong, with the paper's location (section, table, page)")
    kind: Literal["wrong", "misleading", "imprecise", "unsupported", "premise_missing"]
    corrected_text: str = Field(min_length=1, description="The whole turn, corrected, by the same speaker, "
                                                          "in the same spoken style; change as little as possible")
    fact_ids: list[str] = Field(description="IDs of the brief's facts the corrected turn relies on")
    report_only: bool = Field(default=False, description="True only where applying the correction would "
                                                         "destroy a planned moment of the episode. The turn "
                                                         "is then left as it stands and the problem is "
                                                         "reported to the owner instead. Say why in `problem`")


class FactCheck(BaseModel):
    audit: list[ClaimCheck] = Field(description="Every claim about the paper, turn by turn, in script order")
    method_check: str = Field(description="Is the method described correctly and completely enough to rebuild "
                                          "it in your head? Two to four sentences")
    findings: list[Correction]

    @model_validator(mode="after")
    def check_findings(self, info: ValidationInfo) -> "FactCheck":
        ctx = info.context
        if not ctx:
            return self
        errors = []
        audited = {a.turn for a in self.audit}
        unknown_turns = sorted(audited - ctx["turns"])
        if unknown_turns:
            errors.append(f"audit: no such turns {unknown_turns} (turns are addressed like S3.4)")
        missing = [t for t in ctx.get("must_audit", []) if t not in audited]
        if missing:
            errors.append(f"audit: these turns carry fact IDs and must be audited: {', '.join(missing)}")
        flagged = {a.turn for a in self.audit if a.verdict != "correct"}
        found = {c.turn for c in self.findings}
        if flagged - found:
            errors.append(f"findings: a claim in {', '.join(sorted(flagged - found))} is not correct in the audit, "
                          f"so each needs a finding with a corrected text")
        if found - flagged:
            errors.append(f"findings: {', '.join(sorted(found - flagged))} has no claim marked as not correct in "
                          f"the audit; audit it first")
        seen = set()
        for c in self.findings:
            if c.turn not in ctx["turns"]:
                errors.append(f"{c.turn}: no such turn (turns are addressed like S3.4)")
            if c.turn in seen:
                errors.append(f"{c.turn}: more than one finding; put all corrections of a turn into one")
            seen.add(c.turn)
            unknown = sorted(set(c.fact_ids) - ctx["fact_ids"])
            if unknown:
                errors.append(f"{c.turn}: unknown fact IDs (not in the brief): {unknown}")
            if c.kind == "premise_missing" and c.report_only:
                errors.append(f"{c.turn}: a missing premise is fixed by saying it, not reported; "
                              f"put the premise into corrected_text")
            if c.turn == ctx["last_turn"] and not ends_with_catchphrase(c.corrected_text, ctx["catchphrase"]):
                errors.append(f'{c.turn} is the last turn: its corrected text must still end with '
                              f'"{ctx["catchphrase"]}"')
        if errors:
            raise ValueError("; ".join(errors))
        return self


def attention(addressed: list[tuple[str, Turn]]) -> dict[str, list[str]]:
    """Turns worth a second look: absolute words and stated causes, with the words found."""
    def marks(rx):
        out = []
        for where, t in addressed:
            words = sorted({m.group().lower() for m in rx.finditer(t.text)})
            if words:
                out.append(f"{where} ({', '.join(words)})")
        return out
    return {"absolute_turns": marks(ABSOLUTE), "cause_turns": marks(CAUSE)}


def load_factcheck(path) -> FactCheck:
    return FactCheck.model_validate(read_json(path))


def apply_corrections(script: Dialogue, check: FactCheck) -> Dialogue:
    """The script with each finding's turn replaced; word counts updated."""
    by_turn = {c.turn: c for c in check.findings}
    segments = []
    for s in script.segments:
        turns = []
        for i, t in enumerate(s.turns, 1):
            c = by_turn.get(f"{s.id}.{i}")
            if c is None or c.report_only:   # reported to the owner, the turn stays as written
                turns.append(t)
            else:
                turns.append(Turn(speaker=t.speaker, text=c.corrected_text, fact_ids=c.fact_ids))
        segments.append(s.model_copy(update={"turns": turns, "words": count_words(turns)}))
    return Dialogue(segments=segments)


def run(ctx: RunContext) -> None:
    cfg = ctx.config
    s = ctx.settings
    plan = load_plan(ctx.ws.plan)
    script = load_dialogue(ctx.ws.edited)
    briefs = {n: load_brief(ctx.ws.brief(n)) for n in s.source_numbers}
    names = host_names(cfg)
    turns = [f"{seg.id}.{i}" for seg in script.segments for i in range(1, len(seg.turns) + 1)]
    addressed = [(f"{seg.id}.{i}", t) for seg in script.segments for i, t in enumerate(seg.turns, 1)]
    must_audit = [w for w, t in addressed if t.fact_ids]

    check = chat_json(
        ctx.client, FactCheck,
        render("factcheck", **show_context(ctx), papers=paper_context(ctx),
               briefs=[{"n": n, "json": dumps(b)} for n, b in briefs.items()],
               script=numbered_script(script.segments, names), signoff_name=names[plan.signoff_by],
               must_audit=must_audit, **attention(addressed)),
        step="factcheck", model=cfg.pipeline.model_for("factcheck"),
        temperature=cfg.pipeline.temperature_for("factcheck"), log=ctx.log,
        max_retries=cfg.pipeline.llm.max_validation_retries,
        context={"turns": set(turns), "last_turn": turns[-1], "catchphrase": cfg.show.catchphrase,
                 "must_audit": must_audit,
                 "fact_ids": {f.id for b in briefs.values() for f in b.facts}},
    )
    final = apply_corrections(script, check)
    verdicts = {}
    for a in check.audit:
        verdicts[a.verdict] = verdicts.get(a.verdict, 0) + 1
    ctx.say(f"  audit: {len(check.audit)} claims in {len({a.turn for a in check.audit})} turns ("
            + ", ".join(f"{n} {v}" for v, n in sorted(verdicts.items())) + ")")
    kinds = {}
    for c in check.findings:
        kinds[c.kind] = kinds.get(c.kind, 0) + 1
    summary = ", ".join(f"{n} {k}" for k, n in sorted(kinds.items())) or "nothing to correct"
    held = [c.turn for c in check.findings if c.report_only]
    ctx.say(f"  {len(check.findings)} findings ({summary}); {final.words} words")
    if held:
        ctx.say(f"  reported, not applied (a planned moment): {', '.join(held)}")
    write_json(ctx.ws.factcheck, check)
    write_json(ctx.ws.script, final)


__all__ = ["ClaimCheck", "Correction", "FactCheck", "apply_corrections", "attention", "load_factcheck", "run"]
