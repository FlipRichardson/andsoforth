"""Step 4: editor (SPEC 4, step 4). Two passes.

Pass 1, notes (temperature of step "editor"): one call reads the whole
draft (03_dialogue.json) with the paper, brief, plan, character cards and
the code-check findings, and writes notes per segment: what to cut (with
where it was said first), what to add, what to restyle, what to keep, and
whether the segment needs a rewrite at all. Saved in 04_notes.json.

Pass 2, rewrite (temperature of step "rewrite"): one call per segment, in
order, with the notes and the edited segments so far. The same hard rules
as step 3 (SegmentDialogue) and a tighter length range (editor_min_ratio
to editor_max_ratio of the budget, one retry). A segment the notes mark
"keep" is copied unchanged if it is within that range and its first
speaker still differs from the previous segment's last one; otherwise it
is rewritten anyway. Each finished segment is saved in 04_segments/ at
once, so a resume continues with the next one.

Why a rewrite and not a list of edits: owner's decision 2026-12-14, see
prompts/editor.md and docs/llm-notes.md. The fact check (step 5) checks
the edited script, so errors a rewrite introduces are caught there.

Output: 04_edited.json (the Dialogue format of step 3).
"""
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from ..llm import chat_json, dumps
from ..prompting import render
from .brief import load_brief
from .checks import Finding, check_script
from .context import host_cards
from .dialogue import (
    Dialogue,
    SegmentText,
    chat_segment,
    host_names,
    load_dialogue,
    numbered_script,
    paper_context,
    script_text,
    segment_context,
    segment_prompt_args,
    show_context,
)
from .plan import load_plan
from .runner import RunContext
from .workspace import read_json, write_json


class SegmentNotes(BaseModel):
    id: str = Field(description="The segment's ID from the plan (S1, S2, ...)")
    action: Literal["rewrite", "keep"] = Field(
        description="keep only if the segment is good as it is and within its length range")
    cut: list[str] = Field(description="What to drop or shorten, with turn addresses; for repetition, "
                                       "where it was said first and is kept")
    add: list[str] = Field(description="What is missing, concretely, and how many words the segment is short")
    restyle: list[str] = Field(description="Exchanges to rewrite, with turn addresses, and what to do instead")
    keep: list[str] = Field(description="What works and must survive the rewrite, with turn addresses")


class EditorNotes(BaseModel):
    overall: str = Field(description="The draft's main problems and strengths as a whole, in a few sentences")
    segments: list[SegmentNotes]

    @model_validator(mode="after")
    def check_segments(self, info: ValidationInfo) -> "EditorNotes":
        ctx = info.context
        if ctx:
            ids = [s.id for s in self.segments]
            if ids != ctx["segment_ids"]:
                raise ValueError(f"one entry per segment in the plan's order: {ctx['segment_ids']}, not {ids}")
        return self


def findings_text(findings: list[Finding]) -> str:
    return "\n".join(f"- {f.where} {f.rule}: {f.message}" for f in findings)


def load_notes(path) -> EditorNotes:
    return EditorNotes.model_validate(read_json(path))


def run(ctx: RunContext) -> None:
    cfg = ctx.config
    s = ctx.settings
    plan = load_plan(ctx.ws.plan)
    draft = load_dialogue(ctx.ws.dialogue)
    briefs = {n: load_brief(ctx.ws.brief(n)) for n in s.source_numbers}
    fact_ids = {f.id for b in briefs.values() for f in b.facts}
    names = host_names(cfg)
    length = cfg.pipeline.length
    if [x.id for x in draft.segments] != [x.id for x in plan.segments]:
        raise ValueError("the draft's segments do not match the plan; rerun step 3")

    findings = check_script(draft.segments, cfg, signoff=plan.signoff_by,
                            spoken={s.id: s.spoken_numbers for s in plan.segments},
                            argues_in=next((s.id for s in plan.segments
                                             for m in s.moments if m.kind == "disagreement"), None),
                            worked={s.id for s in plan.segments
                                    if any(m.kind == "mini_example" for m in s.moments)})
    ranges = {seg.id: (round(seg.word_budget * length.editor_min_ratio),
                       round(seg.word_budget * length.editor_max_ratio)) for seg in plan.segments}
    stable = dict(
        **show_context(ctx),
        papers=paper_context(ctx), briefs=[{"n": n, "json": dumps(b)} for n, b in briefs.items()],
        plan=dumps(plan.model_dump(mode="json", exclude={"warnings", "target_words"})),
        hosts=host_cards(cfg), signoff_name=names[plan.signoff_by],
        draft=numbered_script(draft.segments, names), findings=findings_text(findings),
    )

    # pass 1: notes on the whole draft
    if ctx.ws.editor_notes.exists():
        notes = load_notes(ctx.ws.editor_notes)
        ctx.say("  notes: kept from an earlier run")
    else:
        length_note = "; ".join(f"{sid} {lo} to {hi} words (draft {d.words})"
                                for (sid, (lo, hi)), d in zip(ranges.items(), draft.segments))
        notes = chat_json(
            ctx.client, EditorNotes,
            render("editor", **stable, task="notes", segment_ids=list(ranges), length_note=length_note),
            step="editor", model=cfg.pipeline.model_for("editor"),
            temperature=cfg.pipeline.temperature_for("editor"), log=ctx.log, label="notes",
            max_retries=cfg.pipeline.llm.max_validation_retries,
            context={"segment_ids": list(ranges)},
        )
        write_json(ctx.ws.editor_notes, notes)
        rewrite = [n.id for n in notes.segments if n.action == "rewrite"]
        ctx.say(f"  notes: {len(rewrite)} of {len(notes.segments)} segments to rewrite ({', '.join(rewrite)})")

    # pass 2: each segment, in order
    ctx.ws.edited_segments_dir.mkdir(parents=True, exist_ok=True)
    done: list[SegmentText] = []
    for i, (seg, old, note) in enumerate(zip(plan.segments, draft.segments, notes.segments)):
        path = ctx.ws.edited_segments_dir / f"{seg.id}.json"
        if path.exists():
            done.append(SegmentText.model_validate(read_json(path)))
            ctx.say(f"  {seg.id}: kept from an earlier run")
            continue

        previous = done[-1].turns[-1].speaker if done else None
        lo, hi = ranges[seg.id]
        keep_ok = lo <= old.words <= hi and old.turns[0].speaker != previous
        if note.action == "keep" and keep_ok:
            result = old.model_copy(update={"kept": True, "length_retry": False, "warnings": []})
            ctx.say(f"  {seg.id}: kept as drafted ({old.words} words)")
        else:
            messages = render(
                "editor", **stable, task="rewrite", notes=dumps(notes),
                so_far=script_text(done, names) if done else "", draft_turns=len(old.turns),
                **segment_prompt_args(plan, seg, i, previous, names, lo, hi),
            )
            vctx = segment_context(cfg, plan, seg, i, previous, fact_ids)
            out, words, retry, warnings = chat_segment(ctx, messages, seg=seg, label=seg.id, context=vctx,
                                                       lo=lo, hi=hi, step="rewrite")
            if note.action == "keep":
                warnings.insert(0, "marked keep, but rewritten: out of the length range or the first speaker "
                                   "clashed with the previous segment")
            result = SegmentText(id=seg.id, part=seg.part, title=seg.title, lead=seg.lead,
                                 word_budget=seg.word_budget, words=words, length_retry=retry,
                                 warnings=warnings, turns=out.turns)
            ctx.say(f"  {seg.id}: {len(out.turns)} turns, {words} words (budget {seg.word_budget}, "
                    f"draft {old.words})" + (", after a length retry" if retry else ""))
            for w in warnings:
                ctx.say(f"  warning: {seg.id}: {w}")
        write_json(path, result)
        done.append(result)

    edited = Dialogue(segments=done)
    ctx.say(f"  {edited.words} words in total (draft {draft.words}, plan {sum(x.word_budget for x in plan.segments)})")
    write_json(ctx.ws.edited, edited)


__all__ = ["EditorNotes", "SegmentNotes", "findings_text", "load_notes", "run"]
