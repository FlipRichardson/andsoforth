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
    warnings: list[str] = []
    turns: list[Turn]


class Dialogue(BaseModel):
    segments: list[SegmentText]

    @property
    def words(self) -> int:
        return sum(s.words for s in self.segments)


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


def load_dialogue(path) -> Dialogue:
    return Dialogue.model_validate(read_json(path))


LENGTH_FEEDBACK = (
    "Your segment has {words} words, but its budget is {budget} words (allowed: {lo} to {hi}). "
    "Write the whole segment again with about {budget} words. {advice} "
    "Keep the key points, the planned moments and all other rules."
)


def _segment_context(cfg, plan: PlanFile, seg: Segment, index: int, previous: str | None,
                     fact_ids: set[str]) -> dict:
    last = index == len(plan.segments) - 1
    return {
        "previous_speaker": previous,
        "cold_open": seg.part == "cold_open",
        "signoff": plan.signoff_by if last else None,
        "catchphrase": cfg.show.catchphrase,
        "fact_ids": fact_ids,
    }


def run(ctx: RunContext) -> None:
    cfg = ctx.config
    s = ctx.settings
    plan = load_plan(ctx.ws.plan)
    briefs = {n: load_brief(ctx.ws.brief(n)) for n in s.source_numbers}
    meta = {m["n"]: m for m in read_json(ctx.ws.meta)["sources"]}
    fact_ids = {f.id for b in briefs.values() for f in b.facts}
    names = {key: cfg.cast.characters[key].name for key in cfg.show.hosts}
    length = cfg.pipeline.length
    step_args = dict(step="dialogue", model=cfg.pipeline.model_for("dialogue"),
                     temperature=cfg.pipeline.temperature_for("dialogue"), log=ctx.log,
                     max_retries=cfg.pipeline.llm.max_validation_retries)

    papers = []
    for n in s.source_numbers:
        parts = load_source(ctx.ws.source_md(n))
        m = meta[n]
        papers.append({"n": n, "title": m.get("title"), "authors": m.get("authors") or ["(unknown)"],
                       "year": m.get("year") or "(unknown)",
                       "main": parts.main, "appendix": parts.appendix or "(none)"})
    stable = dict(
        show_name=cfg.show.name, catchphrase=cfg.show.catchphrase, style_rules=cfg.show.style_rules,
        banned_phrases=cfg.show.banned_phrases, max_turn_words=cfg.show.max_turn_words,
        listener=s.listener, listener_text=cfg.profiles.listener_modes[s.listener],
        banter=s.banter, banter_text=cfg.profiles.banter_levels[s.banter],
        papers=papers, briefs=[{"n": n, "json": dumps(b)} for n, b in briefs.items()],
        plan=dumps(plan.model_dump(mode="json", exclude={"warnings", "target_words"})),
        hosts=host_cards(cfg), signoff_name=names[plan.signoff_by],
    )
    first_body = next(i for i, seg in enumerate(plan.segments) if seg.part != "cold_open")

    ctx.ws.segments_dir.mkdir(parents=True, exist_ok=True)
    done: list[SegmentText] = []
    for i, seg in enumerate(plan.segments):
        path = ctx.ws.segments_dir / f"{seg.id}.json"
        if path.exists():
            done.append(SegmentText.model_validate(read_json(path)))
            ctx.say(f"  {seg.id}: kept from an earlier run")
            continue

        previous = done[-1].turns[-1].speaker if done else None
        lo = round(seg.word_budget * length.segment_min_ratio)
        hi = round(seg.word_budget * length.segment_max_ratio)
        lead = names[seg.lead]
        messages = render(
            "dialogue", **stable,
            so_far=script_text(done, names) if done else "",
            segment=dumps(seg), segment_id=seg.id, part=seg.part, lead=lead,
            other=next(names[k] for k in names if k != seg.lead),
            budget=seg.word_budget, lo=lo, hi=hi,
            previous_name=names[previous] if previous else None,
            is_cold_open=seg.part == "cold_open", is_greeting=i == first_body,
            is_last=i == len(plan.segments) - 1,
        )
        vctx = _segment_context(cfg, plan, seg, i, previous, fact_ids)
        out = chat_json(ctx.client, SegmentDialogue, messages, label=seg.id, context=vctx, **step_args)
        words = count_words(out.turns)
        retry, warnings = False, []
        if not lo <= words <= hi:
            retry = True
            advice = "Cut what is least needed." if words > hi else "Develop the key points further; do not pad."
            feedback = LENGTH_FEEDBACK.format(words=words, budget=seg.word_budget, lo=lo, hi=hi, advice=advice)
            messages = messages + [{"role": "assistant", "content": out.model_dump_json()},
                                   {"role": "user", "content": feedback}]
            first_words = words
            out = chat_json(ctx.client, SegmentDialogue, messages, label=f"{seg.id} length", context=vctx,
                            **step_args)
            words = count_words(out.turns)
            if not lo <= words <= hi:
                warnings.append(f"{words} words for a budget of {seg.word_budget} (allowed {lo} to {hi}), "
                                f"after one retry (first try: {first_words}).")

        result = SegmentText(id=seg.id, part=seg.part, title=seg.title, lead=seg.lead,
                             word_budget=seg.word_budget, words=words, length_retry=retry,
                             warnings=warnings, turns=out.turns)
        write_json(path, result)
        done.append(result)
        ctx.say(f"  {seg.id}: {len(out.turns)} turns, {words} words (budget {seg.word_budget})"
                + (", after a length retry" if retry else ""))
        for w in warnings:
            ctx.say(f"  warning: {seg.id}: {w}")

    dialogue = Dialogue(segments=done)
    ctx.say(f"  {dialogue.words} words in total (plan {sum(x.word_budget for x in plan.segments)})")
    write_json(ctx.ws.dialogue, dialogue)


__all__ = ["Dialogue", "SegmentDialogue", "SegmentText", "Turn", "count_words", "ends_with_catchphrase",
           "load_dialogue", "run", "script_text"]
