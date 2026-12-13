"""Step 1: brief per source (SPEC 4, step 1). Temperature 0.2.

What the paper says, before anyone decides how to tell it: research
question, the method in four parts, facts with IDs and locations, the one
thing to remember, weaknesses, surprises, terms, analogies, open questions,
and what matters from the appendix and the references.

Output: 01_brief_<n>.json.
"""
import re
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from ..llm import chat_json
from ..prompting import render
from .prepare import load_source
from .runner import RunContext
from .workspace import read_json, write_json

FACT_ID = re.compile(r"^F[1-9]\d*$")


class Fact(BaseModel):
    id: str = Field(description="F1, F2, ... in order of appearance")
    statement: str = Field(description="One precise claim of the paper, with exact numbers and units as printed")
    location: str = Field(description="Where it is stated, e.g. 'Section 3.2, page 5' or 'Table 3, page 9'")
    part: Literal["main", "appendix", "references"]
    kind: Literal["result", "method", "setup", "claim", "limitation", "background"]


class Point(BaseModel):
    text: str
    fact_ids: list[str] = Field(description="IDs of the facts this point rests on; may be empty")


class MethodPart(BaseModel):
    text: str
    fact_ids: list[str]


class Method(BaseModel):
    intuition: MethodPart = Field(description="The idea in plain words, without formulas")
    how_it_works: MethodPart = Field(description="The mechanism step by step, concrete enough to rebuild it in your head")
    why_it_works: MethodPart = Field(description="Why the mechanism should work, as argued or shown in the paper")
    whats_new: MethodPart = Field(description="What is new compared to earlier work, as the paper positions itself")


class Term(BaseModel):
    term: str
    explanation: str = Field(description="One or two sentences a listener can follow by ear")


class Analogy(BaseModel):
    analogy: str = Field(description="An everyday comparison for a key idea (general knowledge, not from the paper)")
    maps: str = Field(description="What corresponds to what")
    breaks_where: str = Field(description="Where the analogy stops being true")


class PriorWork(BaseModel):
    work: str = Field(description="The cited work as given in the references (authors, year, short title)")
    relation: str = Field(description="How this paper builds on it or differs from it")


class Brief(BaseModel):
    research_question: str
    why_it_matters: str
    method: Method
    facts: list[Fact] = Field(min_length=5)
    key_result_ids: list[str] = Field(min_length=1, description="The facts that are the main results")
    one_thing_to_remember: str = Field(description="The key message in one sentence")
    weaknesses: list[Point] = Field(description="Weaknesses and limits, stated by the paper or visible in it")
    surprises: list[Point]
    terms: list[Term]
    analogies: list[Analogy]
    open_questions: list[str]
    appendix_highlights: list[Point] = Field(description="Important content from the appendix, e.g. ablations")
    prior_work: list[PriorWork] = Field(description="The earlier work the paper builds on, from related work and references")

    @model_validator(mode="after")
    def fact_ids_are_consistent(self) -> "Brief":
        ids = [f.id for f in self.facts]
        bad = [i for i in ids if not FACT_ID.match(i)]
        if bad:
            raise ValueError(f"fact IDs must look like F1, F2, ...: {bad}")
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate fact IDs: {dupes}")
        known = set(ids)
        referenced = set(self.key_result_ids)
        for part in (self.method.intuition, self.method.how_it_works, self.method.why_it_works, self.method.whats_new):
            referenced |= set(part.fact_ids)
        for point in self.weaknesses + self.surprises + self.appendix_highlights:
            referenced |= set(point.fact_ids)
        unknown = sorted(referenced - known)
        if unknown:
            raise ValueError(f"these fact IDs are referenced but not defined in facts: {unknown}")
        return self

    def fact(self, fact_id: str) -> Fact:
        return next(f for f in self.facts if f.id == fact_id)


def load_brief(path) -> Brief:
    return Brief.model_validate(read_json(path))


def run(ctx: RunContext) -> None:
    cfg = ctx.config.pipeline
    meta = {m["n"]: m for m in read_json(ctx.ws.meta)["sources"]}
    for n in ctx.settings.source_numbers:
        out = ctx.ws.brief(n)
        if out.exists():
            continue
        parts = load_source(ctx.ws.source_md(n))
        m = meta[n]
        brief = chat_json(
            ctx.client, Brief,
            render(
                "brief",
                title=m.get("title") or "(unknown)",
                authors=", ".join(m.get("authors") or []) or "(unknown)",
                year=m.get("year") or "(unknown)",
                main_text=parts.main,
                appendix=parts.appendix or "(none)",
                references=parts.references or "(none)",
                director_note=ctx.settings.director_note,
            ),
            step="brief", model=cfg.model_for("brief"), temperature=cfg.temperature_for("brief"),
            log=ctx.log, label=f"source {n}", max_retries=cfg.llm.max_validation_retries,
        )
        ctx.say(f"  source {n}: {len(brief.facts)} facts, {len(brief.key_result_ids)} key results")
        write_json(out, brief)


__all__ = ["Brief", "Fact", "Point", "load_brief", "run"]
