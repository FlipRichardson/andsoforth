"""Step 5: fact check with corrections (SPEC 4, step 5). Temperature 0.

One call with the paper (main text and appendix), the brief and the edited
script with turn addresses (S3.4) and fact IDs. The result is a check of
the method's description and a list of findings (turn, claim, problem,
kind, corrected text of the whole turn), applied in code: the turn's text
and fact IDs are replaced, the speaker stays. Corrections are local, so a
list is the right form here (unlike the editor, step 4).

Hard rules (validation error -> back to the model): the turn exists, at
most one finding per turn, fact IDs from the brief, a correction of the
last turn still ends with the catchphrase.

Output: 05_factcheck.json (the report), 05_script.json (the final script,
Dialogue format).
"""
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


class Correction(BaseModel):
    turn: str = Field(description="The turn's address, e.g. S3.4")
    claim: str = Field(description="What the turn claims, quoted or summarised")
    problem: str = Field(description="What is wrong, with the paper's location (section, table, page)")
    kind: Literal["wrong", "misleading", "imprecise", "unsupported"]
    corrected_text: str = Field(min_length=1, description="The whole turn, corrected, by the same speaker, "
                                                          "in the same spoken style; change as little as possible")
    fact_ids: list[str] = Field(description="IDs of the brief's facts the corrected turn relies on")


class FactCheck(BaseModel):
    method_check: str = Field(description="Is the method described correctly and completely enough to rebuild "
                                          "it in your head? Two to four sentences")
    findings: list[Correction]

    @model_validator(mode="after")
    def check_findings(self, info: ValidationInfo) -> "FactCheck":
        ctx = info.context
        if not ctx:
            return self
        errors = []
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
            if c.turn == ctx["last_turn"] and not ends_with_catchphrase(c.corrected_text, ctx["catchphrase"]):
                errors.append(f'{c.turn} is the last turn: its corrected text must still end with '
                              f'"{ctx["catchphrase"]}"')
        if errors:
            raise ValueError("; ".join(errors))
        return self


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
            turns.append(Turn(speaker=t.speaker, text=c.corrected_text, fact_ids=c.fact_ids) if c else t)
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

    check = chat_json(
        ctx.client, FactCheck,
        render("factcheck", **show_context(ctx), papers=paper_context(ctx),
               briefs=[{"n": n, "json": dumps(b)} for n, b in briefs.items()],
               script=numbered_script(script.segments, names), signoff_name=names[plan.signoff_by]),
        step="factcheck", model=cfg.pipeline.model_for("factcheck"),
        temperature=cfg.pipeline.temperature_for("factcheck"), log=ctx.log,
        max_retries=cfg.pipeline.llm.max_validation_retries,
        context={"turns": set(turns), "last_turn": turns[-1], "catchphrase": cfg.show.catchphrase,
                 "fact_ids": {f.id for b in briefs.values() for f in b.facts}},
    )
    final = apply_corrections(script, check)
    kinds = {}
    for c in check.findings:
        kinds[c.kind] = kinds.get(c.kind, 0) + 1
    summary = ", ".join(f"{n} {k}" for k, n in sorted(kinds.items())) or "nothing to correct"
    ctx.say(f"  {len(check.findings)} findings ({summary}); {final.words} words")
    write_json(ctx.ws.factcheck, check)
    write_json(ctx.ws.script, final)


__all__ = ["Correction", "FactCheck", "apply_corrections", "load_factcheck", "run"]
