"""Step 3: dialogue per segment (SPEC 4, step 3). Temperature 0.75.

Segments are written one after another. Each call gets the paper (main
text and appendix; the references are covered by the brief's prior work),
the brief, the whole plan, the character cards, the dialogue so far and the
segment to write. The stable parts come first so Mistral's prompt cache can
reuse them from segment to segment.

Hard rules (validation error -> back to the model): structure that later
steps rely on, see SegmentDialogue.check_rules. Style rules (turn length,
banned phrases, talk share, ...) are the non-blocking code checks (SPEC 5).

Length (SPEC 5): a segment below segment_min_ratio or above
segment_max_ratio of its word budget is requested again, once, with the
measured count. If the retry is still outside, it is kept with a warning.

Each finished segment is saved in 03_segments/ at once, so an interruption
never loses a paid segment; a resume continues with the next one.
Output: 03_dialogue.json.
"""
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from ..llm import chat_json, dumps
from ..prompting import render
from .brief import load_brief
from .context import host_cards
from .plan import PlanFile, Segment, load_plan
from .prepare import load_source
from .runner import RunContext
from .workspace import read_json, write_json

Speaker = Literal["nora", "theo"]  # the duo; trio and stand-in come with milestone 5


class Turn(BaseModel):
    speaker: Speaker
    text: str = Field(min_length=1, description="What is said: spoken English, numbers spelled out, no tags or stage directions")
    fact_ids: list[str] = Field(description="IDs of the brief's facts this turn states or relies on; empty if none")


class SegmentDialogue(BaseModel):
    """What the model returns for one segment."""
    turns: list[Turn] = Field(min_length=2)

    @model_validator(mode="after")
    def check_rules(self, info: ValidationInfo) -> "SegmentDialogue":
        ctx = info.context
        if not ctx:
            return self
        errors = []
        turns = self.turns
        prev = ctx.get("previous_speaker")
        if prev and turns[0].speaker == prev:
            errors.append(f"the first turn must not be {prev}'s: {prev} spoke last in the previous segment")
        if ctx.get("cold_open") and not 2 <= len(turns) <= 4:
            errors.append(f"the cold open has two to four turns, not {len(turns)}")
        unknown = sorted({f for t in turns for f in t.fact_ids} - ctx["fact_ids"])
        if unknown:
            errors.append(f"unknown fact IDs (not in the brief): {unknown}")
        signoff = ctx.get("signoff")
        if signoff:
            if turns[-1].speaker != signoff:
                errors.append(f"{signoff} signs off: the last turn must be {signoff}'s")
            if not ends_with_catchphrase(turns[-1].text, ctx["catchphrase"]):
                errors.append(f'the last turn must end with the catchphrase "{ctx["catchphrase"]}", '
                              f"worked into the final sentence")
        if errors:
            raise ValueError("; ".join(errors))
        return self


class SegmentText(BaseModel):
    """One written segment, as saved in 03_segments/<id>.json and in 03_dialogue.json."""
    id: str
    part: str
    title: str
    lead: Speaker
    word_budget: int
    words: int
    length_retry: bool = False
    kept: bool = False          # step 4: the editor kept the draft segment unchanged
    warnings: list[str] = []
    turns: list[Turn]


class Dialogue(BaseModel):
    segments: list[SegmentText]
    # True when --max-segments stopped the step early: the segments written are
    # real and are reused, but the script is not the whole episode.
    partial: bool = False

    @property
    def words(self) -> int:
        return sum(s.words for s in self.segments)


def is_partial(path) -> bool:
    """Whether a written 03_dialogue.json holds only the first few segments."""
    return bool(path.exists() and read_json(path).get("partial"))


def _plain(text: str) -> str:
    return " ".join(re.sub(r"[^a-z]+", " ", text.lower()).split())


def ends_with_catchphrase(text: str, catchphrase: str) -> bool:
    """'...scaling laws, and so on, and so forth.' ends with 'and so on, and so forth'."""
    return _plain(text).endswith(_plain(catchphrase))


def count_words(turns: list[Turn]) -> int:
    return sum(len(t.text.split()) for t in turns)


def script_text(segments: list[SegmentText], names: dict[str, str]) -> str:
    """The dialogue as plain text with segment headers, for prompts."""
    blocks = []
    for s in segments:
        lines = [f"[{s.id} {s.part}: {s.title}]"]
        lines += [f"{names[t.speaker].upper()}: {t.text}" for t in s.turns]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def numbered_script(segments: list[SegmentText], names: dict[str, str]) -> str:
    """The script with turn addresses (S3.4) and fact IDs, for the editor and the fact check."""
    blocks = []
    for s in segments:
        lines = [f"[{s.id} {s.part}: {s.title}; lead {names[s.lead]}; {s.words} words, budget {s.word_budget}]"]
        for i, t in enumerate(s.turns, 1):
            facts = f"  [{', '.join(t.fact_ids)}]" if t.fact_ids else ""
            lines.append(f"{s.id}.{i} {names[t.speaker].upper()}: {t.text}{facts}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def load_dialogue(path) -> Dialogue:
    return Dialogue.model_validate(read_json(path))


LENGTH_FEEDBACK = (
    "Your segment has {words} words, but its budget is {budget} words (allowed: {lo} to {hi}). "
    "Write the whole segment again with about {budget} words. {advice} "
    "Keep the key points, the planned moments and all other rules."
)


def segment_context(cfg, plan: PlanFile, seg: Segment, index: int, previous: str | None,
                     fact_ids: set[str]) -> dict:
    last = index == len(plan.segments) - 1
    return {
        "previous_speaker": previous,
        "cold_open": seg.part == "cold_open",
        "signoff": plan.signoff_by if last else None,
        "catchphrase": cfg.show.catchphrase,
        "fact_ids": fact_ids,
    }


def paper_context(ctx: RunContext) -> list[dict]:
    """The sources for script prompts: metadata, main text and appendix (the references are
    covered by the brief's prior work)."""
    meta = {m["n"]: m for m in read_json(ctx.ws.meta)["sources"]}
    papers = []
    for n in ctx.settings.source_numbers:
        parts = load_source(ctx.ws.source_md(n))
        m = meta[n]
        papers.append({"n": n, "title": m.get("title"), "authors": m.get("authors") or ["(unknown)"],
                       "year": m.get("year") or "(unknown)",
                       "main": parts.main, "appendix": parts.appendix or "(none)"})
    return papers


def show_context(ctx: RunContext) -> dict:
    """Show and episode settings every script-writing prompt gets (steps 3 to 5)."""
    cfg, s = ctx.config, ctx.settings
    return dict(
        show_name=cfg.show.name, catchphrase=cfg.show.catchphrase, style_rules=cfg.show.style_rules,
        banned_phrases=cfg.show.banned_phrases, max_turn_words=cfg.show.max_turn_words,
        listener=s.listener, listener_text=cfg.profiles.listener_modes[s.listener],
        banter=s.banter, banter_text=cfg.profiles.banter_levels[s.banter],
    )


def host_names(config) -> dict[str, str]:
    return {key: config.cast.characters[key].name for key in config.show.hosts}


def segment_prompt_args(plan: PlanFile, seg: Segment, index: int, previous: str | None,
                        names: dict[str, str], lo: int, hi: int) -> dict:
    """The per-segment part of a segment prompt (step 3 and the editor's rewrite)."""
    first_body = next(i for i, x in enumerate(plan.segments) if x.part != "cold_open")
    return dict(
        segment=dumps(seg), segment_id=seg.id, part=seg.part, lead=names[seg.lead],
        other=next(names[k] for k in names if k != seg.lead),
        budget=seg.word_budget, lo=lo, hi=hi,
        previous_name=names[previous] if previous else None,
        layer=seg.layer, spoken_numbers=seg.spoken_numbers,
        is_reporting=seg.part in ("does_it_work", "so_what"),
        is_cold_open=seg.part == "cold_open", is_greeting=index == first_body,
        is_last=index == len(plan.segments) - 1,
    )


def chat_segment(ctx: RunContext, messages: list[dict], *, seg: Segment, label: str, context: dict,
                 lo: int, hi: int, step: str) -> tuple[SegmentDialogue, int, bool, list[str]]:
    """One segment from the model, with one length retry (SPEC 5).
    Returns the turns, their word count, whether a retry happened, and warnings."""
    cfg = ctx.config
    args = dict(step=step, model=cfg.pipeline.model_for(step), temperature=cfg.pipeline.temperature_for(step),
                log=ctx.log, max_retries=cfg.pipeline.llm.max_validation_retries, context=context)
    out = chat_json(ctx.client, SegmentDialogue, messages, label=label, **args)
    words = count_words(out.turns)
    retry, warnings = False, []
    if not lo <= words <= hi:
        retry = True
        advice = "Cut what is least needed." if words > hi else "Develop the key points further; do not pad."
        feedback = LENGTH_FEEDBACK.format(words=words, budget=seg.word_budget, lo=lo, hi=hi, advice=advice)
        messages = messages + [{"role": "assistant", "content": out.model_dump_json()},
                               {"role": "user", "content": feedback}]
        first_words = words
        out = chat_json(ctx.client, SegmentDialogue, messages, label=f"{label} length", **args)
        words = count_words(out.turns)
        if not lo <= words <= hi:
            warnings.append(f"{words} words for a budget of {seg.word_budget} (allowed {lo} to {hi}), "
                            f"after one retry (first try: {first_words}).")
    return out, words, retry, warnings


def run(ctx: RunContext) -> None:
    cfg = ctx.config
    s = ctx.settings
    plan = load_plan(ctx.ws.plan)
    briefs = {n: load_brief(ctx.ws.brief(n)) for n in s.source_numbers}
    fact_ids = {f.id for b in briefs.values() for f in b.facts}
    names = host_names(cfg)
    length = cfg.pipeline.length
    stable = dict(
        **show_context(ctx),
        papers=paper_context(ctx), briefs=[{"n": n, "json": dumps(b)} for n, b in briefs.items()],
        plan=dumps(plan.model_dump(mode="json", exclude={"warnings", "target_words"})),
        hosts=host_cards(cfg), signoff_name=names[plan.signoff_by],
    )

    ctx.ws.segments_dir.mkdir(parents=True, exist_ok=True)
    wanted = plan.segments[:ctx.max_segments] if ctx.max_segments else plan.segments
    if len(wanted) < len(plan.segments):
        ctx.say(f"  only the first {len(wanted)} of {len(plan.segments)} segments")
    done: list[SegmentText] = []
    for i, seg in enumerate(wanted):
        path = ctx.ws.segments_dir / f"{seg.id}.json"
        if path.exists():
            done.append(SegmentText.model_validate(read_json(path)))
            ctx.say(f"  {seg.id}: kept from an earlier run")
            continue

        previous = done[-1].turns[-1].speaker if done else None
        lo = round(seg.word_budget * length.segment_min_ratio)
        hi = round(seg.word_budget * length.segment_max_ratio)
        messages = render(
            "dialogue", **stable,
            so_far=script_text(done, names) if done else "",
            **segment_prompt_args(plan, seg, i, previous, names, lo, hi),
        )
        vctx = segment_context(cfg, plan, seg, i, previous, fact_ids)
        out, words, retry, warnings = chat_segment(ctx, messages, seg=seg, label=seg.id, context=vctx,
                                                   lo=lo, hi=hi, step="dialogue")
        result = SegmentText(id=seg.id, part=seg.part, title=seg.title, lead=seg.lead,
                             word_budget=seg.word_budget, words=words, length_retry=retry,
                             warnings=warnings, turns=out.turns)
        write_json(path, result)
        done.append(result)
        ctx.say(f"  {seg.id}: {len(out.turns)} turns, {words} words (budget {seg.word_budget})"
                + (", after a length retry" if retry else ""))
        for w in warnings:
            ctx.say(f"  warning: {seg.id}: {w}")

    dialogue = Dialogue(segments=done, partial=len(done) < len(plan.segments))
    budget = sum(x.word_budget for x in wanted)
    ctx.say(f"  {dialogue.words} words in total (plan {budget})")
    write_json(ctx.ws.dialogue, dialogue)


__all__ = ["Dialogue", "SegmentDialogue", "SegmentText", "Turn", "chat_segment", "count_words",
           "ends_with_catchphrase", "host_names", "is_partial", "load_dialogue", "numbered_script",
           "paper_context", "run",
           "script_text", "segment_context", "segment_prompt_args", "show_context"]
