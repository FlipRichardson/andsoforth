"""Step 2: episode plan (SPEC 4, step 2). Temperature 0.5.

A story arc instead of the paper's structure: segments with goal, key
points (fact IDs), word budget, leading host, source references and planned
moments. The sign-off host is decided here in code (SPEC 4.2), not by the
model: the other host of the most recently finished episode.

Hard rules (validation error -> back to the model): see Plan.check_rules.
Soft rules (warnings -> review.md): see plan_warnings.

Output: 02_plan.json (the plan plus signoff_by, target_words, warnings).
"""
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, model_validator
from sqlalchemy import Engine, select

from ..db import session_scope
from ..llm import chat_json, dumps
from ..models import Episode
from ..prompting import render
from .brief import Point, load_brief
from .context import host_cards, source_outline
from .runner import RunContext
from .workspace import read_json, write_json

MomentKind = Literal[
    "hook", "one_thing_hint", "one_thing_worked_out", "one_thing_repeated", "prediction",
    "analogy", "analogy_breaks", "mini_example", "disagreement", "interim_summary",
    "light_moment", "cold_open_callback",
]

MOMENTS: dict[str, str] = {
    "hook": "Cold open: a hook that makes the listener curious and never gives away the answer.",
    "one_thing_hint": "The one thing to remember is hinted at early, before it is explained.",
    "one_thing_worked_out": "The one thing to remember is worked out properly (usually in the key idea).",
    "one_thing_repeated": "Wrap-up: the one thing to remember, repeated in other words.",
    "prediction": "A prediction moment: a host (and the listener) guesses a result before it is revealed.",
    "analogy": "At least one analogy for a key idea.",
    "analogy_breaks": "The point where that analogy breaks, said out loud.",
    "mini_example": "A worked mini example with small, concrete numbers.",
    "disagreement": "A real point of disagreement between the hosts, argued with the paper's evidence.",
    "interim_summary": "A short interim summary right after the hardest part.",
    "light_moment": "A light moment that comes out of the content (never delays an explanation).",
    "cold_open_callback": "Wrap-up: a callback to the cold open.",
}
ALWAYS_REQUIRED = [
    "one_thing_hint", "one_thing_worked_out", "one_thing_repeated", "prediction", "analogy",
    "analogy_breaks", "mini_example", "disagreement", "interim_summary",
]
LIGHT_MOMENTS = {"off": (0, 0), "light": (1, 2), "playful": (2, 4)}
COLD_OPEN_WORDS = (40, 120)  # 20 to 40 seconds at about 150 words per minute, with slack
MIN_SEGMENT_WORDS = 150      # about a minute; shorter segments make choppy chapters (plan v1 review)
ONE_THING_WORDS = 25   # the key message has to be repeatable by ear after hearing it once
DASH = re.compile(r"[\u2014\u2013]")  # em and en dash: spoken text never has them (SPEC 5)
EXTRA_SEGMENTS = 3           # at most len(arc) + 3 segments: room to split the key idea, not to slice everything
MAX_SPOKEN_NUMBERS = 3       # numbers the listener actually hears in one segment (owner's review 2026-12-27)
# A worked example is arithmetic the listener follows by ear, so its own numbers
# have to be said. They are listed too and count towards this larger cap.
MAX_SPOKEN_WITH_EXAMPLE = 7
LAYERS = ("build", "stress", "land")  # the key idea in three layers (SPEC 4, owner's review 2026-12-27)
BUILD_SHARE = 0.4            # of the key idea's words: the derivation is the part that must not shrink
NO_MEMORY_YET = "callback to an earlier episode"  # needs the show memory (milestone 5)


class Moment(BaseModel):
    kind: MomentKind
    description: str = Field(description="What happens, concretely, in this episode")


class Segment(BaseModel):
    id: str = Field(description="S1, S2, ... in order")
    part: str = Field(description="The arc part this segment belongs to")
    title: str = Field(description="Short chapter title for podcast apps, at most about six words")
    goal: str = Field(description="What the listener understands after this segment")
    lead: Literal["nora", "theo"]
    key_points: list[Point]
    word_budget: int = Field(gt=0)
    source_refs: list[str] = Field(description="Sections, tables or figures of the paper this segment draws on")
    moments: list[Moment]
    layer: Literal["build", "stress", "land"] | None = Field(
        default=None,
        description="Only for key_idea segments, and required there: which of the three layers this is. "
                    "In order: build, then stress, then land. Null for every other part",
    )
    spoken_numbers: list[str] = Field(
        default_factory=list,
        description="The numbers the listener actually hears in this segment, at most three, written as they "
                    "are said ('fifty-one of fifty-seven tasks'). A number belongs here only if it licenses a "
                    "conclusion the sentence without it would not: 'sixty-seven point six against sixty' does "
                    "not, because 'it won clearly' says the same thing, while 'fifty-one of fifty-seven tasks' "
                    "does, because that is breadth. Every other number stays in the show notes. Key points may "
                    "cite any figure; this field is what is spoken",
    )


class Plan(BaseModel):
    episode_title: str = Field(description="Episode title for podcast apps: short, concrete, no clickbait")
    one_thing_to_remember: str = Field(
        description="The key message in the hosts' own words: ONE sentence of at most 25 words that a "
                    "listener can repeat after hearing it once. No dashes, no semicolons, no list of "
                    "three claims. Say the one thing that stays, not a summary of the paper")
    cold_open_type: str | None = Field(description="One of the allowed cold-open types, or null without cold open")
    disagreement: str = Field(description="The real point of disagreement: the question, and who argues which side")
    segments: list[Segment] = Field(min_length=2)

    @model_validator(mode="after")
    def check_rules(self, info: ValidationInfo) -> "Plan":
        ctx = info.context
        if not ctx:  # loading a saved plan: rules were checked when it was made
            return self
        errors = []
        arc: list[str] = ctx["arc"]
        segs = self.segments

        for i, seg in enumerate(segs, 1):
            if seg.id != f"S{i}":
                errors.append(f"segment {i} must have id 'S{i}', not {seg.id!r}")
            if seg.part not in arc:
                errors.append(f"{seg.id}: part {seg.part!r} is not in this episode's arc {arc}")
            if seg.part != "cold_open" and seg.word_budget < MIN_SEGMENT_WORDS:
                errors.append(f"{seg.id}: at least {MIN_SEGMENT_WORDS} words per segment (outside the cold open); "
                              f"merge it with a neighbour")
        max_segments = len(arc) + EXTRA_SEGMENTS
        if len(segs) > max_segments:
            errors.append(f"{len(segs)} segments are too many: at most {max_segments}. Merge segments; "
                          f"each chapter should carry one clear step of the story")
        order = [arc.index(s.part) for s in segs if s.part in arc]
        if order != sorted(order):
            errors.append(f"segments must follow the arc order {arc}")
        missing_parts = [p for p in arc if p not in {s.part for s in segs}]
        if missing_parts:
            errors.append(f"every arc part needs a segment; missing: {missing_parts}")
        if segs and segs[-1].part != "wrap_up":
            errors.append("the last segment must be the wrap_up")

        # cold open
        if ctx["cold_open"]:
            if not segs or segs[0].part != "cold_open":
                errors.append("the first segment must be the cold_open")
            elif not COLD_OPEN_WORDS[0] <= segs[0].word_budget <= COLD_OPEN_WORDS[1]:
                errors.append(f"cold_open word_budget must be {COLD_OPEN_WORDS[0]} to {COLD_OPEN_WORDS[1]} "
                              f"(twenty to forty seconds), not {segs[0].word_budget}")
            if self.cold_open_type not in ctx["cold_open_types"]:
                errors.append(f"cold_open_type must be one of {ctx['cold_open_types']}")
        elif self.cold_open_type is not None:
            errors.append("cold_open_type must be null: this episode has no cold open")

        # the key idea in three layers, and the numbers the listener hears (owner's review 2026-12-27)
        key_idea = [seg for seg in segs if seg.part == "key_idea"]
        for seg in segs:
            if (seg.part == "key_idea") != (seg.layer is not None):
                errors.append(f"{seg.id}: layer is for key_idea segments and required there"
                              f" (this one is {seg.part!r} with layer {seg.layer!r})")
            has_example = any(m.kind == "mini_example" for m in seg.moments)
            cap = MAX_SPOKEN_WITH_EXAMPLE if has_example else MAX_SPOKEN_NUMBERS
            if len(seg.spoken_numbers) > cap:
                errors.append(f"{seg.id}: {len(seg.spoken_numbers)} spoken_numbers, at most {cap}. "
                              f"Keep the ones that license a conclusion on their own; "
                              f"the rest go in the show notes")
        layers = [seg.layer for seg in key_idea]
        if key_idea and all(layers):   # with a missing layer the error above already says so
            if layers[0] != "build":
                errors.append("the first key_idea segment must be the 'build' layer: the mechanism is derived "
                              "before it is stressed or applied")
            if layers != sorted(layers, key=LAYERS.index):
                errors.append(f"key_idea layers must run in the order {list(LAYERS)}, not {layers}")
            if len(set(layers)) != len(layers):
                errors.append(f"one segment per layer: {layers}")
            build = next(seg for seg in key_idea if seg.layer == "build")
            key_words = sum(seg.word_budget for seg in key_idea)
            if build.word_budget < BUILD_SHARE * key_words:
                errors.append(f"the build segment {build.id} has {build.word_budget} of the key idea's "
                              f"{key_words} words, under {BUILD_SHARE:.0%}. The derivation is the part "
                              f"that must not shrink; take the words from stress or land")
            bigger = [seg.id for seg in segs if seg.word_budget > build.word_budget]
            if bigger:
                errors.append(f"the build segment {build.id} has {build.word_budget} words, but "
                              f"{', '.join(bigger)} {'has' if len(bigger) == 1 else 'have'} more. The core "
                              f"explanation carries the largest budget in the episode: a rushed result is "
                              f"acceptable, a core idea that is not explained is not")

        # the one thing to remember: one sentence the listener can repeat (plan 2.1 run 2026-12-27
        # produced 38 words in three clauses joined by an em dash)
        words = len(self.one_thing_to_remember.split())
        if words > ONE_THING_WORDS:
            errors.append(f"one_thing_to_remember has {words} words: at most {ONE_THING_WORDS}. It is one "
                          f"sentence a listener can repeat after hearing it once, not a summary of the paper")
        if DASH.search(self.one_thing_to_remember):
            errors.append("one_thing_to_remember must not contain an em or en dash: it is spoken aloud. "
                          "Use a comma, or say less")

        # moments
        kinds = [m.kind for s in segs for m in s.moments]
        required = ALWAYS_REQUIRED + (["hook", "cold_open_callback"] if ctx["cold_open"] else [])
        missing = [k for k in required if k not in kinds]
        if missing:
            errors.append(f"required moments missing: {missing}")
        lo, hi = LIGHT_MOMENTS[ctx["banter"]]
        n_light = kinds.count("light_moment")
        if not lo <= n_light <= hi:
            errors.append(f"banter {ctx['banter']!r} needs {lo} to {hi} light_moment(s), not {n_light}")
        placement = {"hook": "cold_open", "one_thing_repeated": "wrap_up", "cold_open_callback": "wrap_up"}
        for seg in segs:
            for m in seg.moments:
                want = placement.get(m.kind)
                if want and seg.part != want:
                    errors.append(f"{seg.id}: moment {m.kind!r} belongs in the {want} segment")

        # facts and length
        unknown = sorted({f for s in segs for p in s.key_points for f in p.fact_ids} - ctx["fact_ids"])
        if unknown:
            errors.append(f"unknown fact IDs (not in the brief): {unknown}")
        total = sum(s.word_budget for s in segs)
        target, tol = ctx["target_words"], ctx["tolerance"]
        if not target * (1 - tol) <= total <= target * (1 + tol):
            errors.append(f"total word budget {total} is outside {int(target * (1 - tol))} to "
                          f"{int(target * (1 + tol))} (target {target})")

        if errors:
            raise ValueError("; ".join(errors))
        return self


class PlanFile(Plan):
    """02_plan.json: the model's plan plus what the code decided."""
    signoff_by: Literal["nora", "theo"]
    target_words: int
    warnings: list[str] = []


def load_plan(path) -> PlanFile:
    return PlanFile.model_validate(read_json(path))


def next_signoff(engine: Engine, episode_id: str) -> str:
    """The other host of the most recently finished episode (SPEC 4.2); nora if none."""
    with session_scope(engine) as s:
        last = s.scalars(
            select(Episode)
            .where(Episode.finished_at.is_not(None), Episode.id != episode_id)
            .order_by(Episode.finished_at.desc())
            .limit(1)
        ).first()
        if last is None or last.signoff_by is None:
            return "nora"
        return "theo" if last.signoff_by == "nora" else "nora"


def arc_parts(config, settings, target_words: int) -> list[dict]:
    """The episode's arc with question, notes, share and word budget per part."""
    arc = {k: v for k, v in settings.arc.items() if settings.cold_open or k != "cold_open"}
    total_share = sum(arc.values())
    parts = []
    for key, share in arc.items():
        part = config.profiles.parts[key]
        pct = share / total_share
        parts.append({
            "key": key, "title": part.title, "question": part.question, "notes": part.notes,
            "share_percent": round(pct * 100), "words": round(pct * target_words),
        })
    return parts


def plan_warnings(plan: Plan) -> list[str]:
    warnings = []
    body = [s for s in plan.segments if s.part != "cold_open"]
    total = sum(s.word_budget for s in body) or 1
    for host in ("nora", "theo"):
        share = sum(s.word_budget for s in body if s.lead == host) / total
        if not 0.35 <= share <= 0.65:
            warnings.append(f"{host.title()} leads {share:.0%} of the words; aim for a balance within about ten points.")
    for a, b in zip(plan.segments, plan.segments[1:]):
        # The wrap-up is often led by the sign-off host; that is fine.
        if a.lead == b.lead and a.part != "cold_open" and b.part != "wrap_up":
            warnings.append(f"{a.id} and {b.id} have the same lead ({a.lead}); alternating usually sounds livelier.")
    return warnings


def run(ctx: RunContext) -> None:
    cfg = ctx.config
    s = ctx.settings
    briefs = {n: load_brief(ctx.ws.brief(n)) for n in s.source_numbers}
    meta = {m["n"]: m for m in read_json(ctx.ws.meta)["sources"]}
    target_words = s.minutes * cfg.show.words_per_minute
    parts = arc_parts(cfg, s, target_words)
    signoff = next_signoff(ctx.engine, ctx.ws.id)
    cold_open_types = [t for t in cfg.profiles.cold_open_types if t != NO_MEMORY_YET]
    fact_ids = {f.id for b in briefs.values() for f in b.facts}
    tolerance = cfg.pipeline.length.plan_tolerance
    lo, hi = LIGHT_MOMENTS[s.banter]

    plan = chat_json(
        ctx.client, Plan,
        render(
            "plan",
            sources=[{"n": n, "title": meta[n].get("title"), "authors": meta[n].get("authors"),
                      "year": meta[n].get("year"), "outline": source_outline(meta[n]),
                      "brief": dumps(briefs[n])} for n in s.source_numbers],
            minutes=s.minutes, target_words=target_words, tolerance_percent=round(tolerance * 100),
            parts=parts, cold_open=s.cold_open, cold_open_types=cold_open_types,
            cold_open_words=COLD_OPEN_WORDS,
            max_segments=len(parts) + EXTRA_SEGMENTS, min_segment_words=MIN_SEGMENT_WORDS,
            listener=s.listener, listener_text=cfg.profiles.listener_modes[s.listener],
            banter=s.banter, banter_text=cfg.profiles.banter_levels[s.banter],
            light_min=lo, light_max=hi,
            profile=s.profile, profile_notes=s.profile_notes, director_note=s.director_note,
            hosts=host_cards(cfg), signoff_name=signoff.title(),
            catchphrase=cfg.show.catchphrase, moments=MOMENTS,
            required=ALWAYS_REQUIRED + (["hook", "cold_open_callback"] if s.cold_open else []),
        ),
        step="plan", model=cfg.pipeline.model_for("plan"), temperature=cfg.pipeline.temperature_for("plan"),
        log=ctx.log, max_retries=cfg.pipeline.llm.max_validation_retries,
        context={"arc": [p["key"] for p in parts], "cold_open": s.cold_open, "banter": s.banter,
                 "cold_open_types": cold_open_types, "fact_ids": fact_ids,
                 "target_words": target_words, "tolerance": tolerance},
    )
    warnings = plan_warnings(plan)
    out = PlanFile(**plan.model_dump(), signoff_by=signoff, target_words=target_words, warnings=warnings)
    total = sum(seg.word_budget for seg in plan.segments)
    ctx.say(f"  {len(plan.segments)} segments, {total} words (target {target_words}), sign-off: {signoff}")
    for w in warnings:
        ctx.say(f"  warning: {w}")

    with session_scope(ctx.engine) as sess:
        ep = sess.get(Episode, ctx.ws.id)
        ep.signoff_by = signoff
        ep.title = plan.episode_title
    write_json(ctx.ws.plan, out)


__all__ = ["MOMENTS", "Plan", "PlanFile", "Segment", "load_plan", "next_signoff", "run"]
