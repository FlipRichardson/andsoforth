"""review.md: a readable view of an episode for the owner (CLAUDE.md: the
owner judges content). Built from whatever outputs exist, without an LLM,
after every run. Sections are added as later steps exist.
"""
from .brief import load_brief
from .plan import MOMENTS, load_plan
from .runner import load_settings
from .workspace import Workspace, read_json, write_text


def _facts(ids: list[str]) -> str:
    return f" ({', '.join(ids)})" if ids else ""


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
    if not warnings:
        return []
    return ["## Warnings", ""] + [f"- {w}" for w in warnings] + [""]


def _brief(ws: Workspace, n: int) -> list[str]:
    b = load_brief(ws.brief(n))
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


def _plan(ws: Workspace) -> list[str]:
    p = load_plan(ws.plan)
    total = sum(s.word_budget for s in p.segments)
    out = ["## Plan", "",
           f"**Episode title:** {p.episode_title}", "",
           f"**The one thing to remember:** {p.one_thing_to_remember}", "",
           f"**Cold open:** {p.cold_open_type or 'none'}. **Sign-off:** {p.signoff_by.title()}. "
           f"**Length:** {total} words, about {total / 150:.1f} minutes (target {p.target_words}).", "",
           f"**Disagreement:** {p.disagreement}", "",
           "| # | Part | Title | Lead | Words | Moments |", "|---|---|---|---|---|---|"]
    for s in p.segments:
        moments = ", ".join(m.kind for m in s.moments) or "-"
        out.append(f"| {s.id} | {s.part} | {s.title} | {s.lead.title()} | {s.word_budget} | {moments} |")
    out.append("")
    for s in p.segments:
        out += [f"### {s.id} {s.title} ({s.part}, {s.lead.title()}, {s.word_budget} words)", "",
                f"*Goal:* {s.goal}", ""]
        out += [f"- {kp.text}{_facts(kp.fact_ids)}" for kp in s.key_points]
        if s.moments:
            out.append("")
            out += [f"- **{m.kind}**: {m.description}" for m in s.moments]
        if s.source_refs:
            out += ["", f"*Sources:* {'; '.join(s.source_refs)}"]
        out.append("")
    return out


def _questions(ws: Workspace) -> list[str]:
    """Reading questions for the owner, for the furthest step reached."""
    if ws.plan.exists():
        qs = [
            "Is the story arc right for this paper? Would you cut, merge or reorder segments?",
            "Is the method (key idea segments) given enough room, and in the right order?",
            "Is the disagreement a real one, and are both sides fair?",
            "Do the planned moments fit (prediction, analogy and where it breaks, mini example)?",
            "Is the episode title good?",
        ]
    elif any(ws.brief(n).exists() for n in load_settings(ws).source_numbers):
        qs = ["Is the method explained thoroughly enough to rebuild it in your head?",
              "Is the one thing to remember the right one?", "Is anything important missing?"]
    else:
        return []
    return ["## Questions for the owner", ""] + [f"{i}. {q}" for i, q in enumerate(qs, 1)] + [""]


def write_review(ws: Workspace) -> None:
    settings = load_settings(ws)
    lines = _header(ws) + _warnings(ws) + _questions(ws)
    for n in settings.source_numbers:
        if ws.brief(n).exists():
            lines += _brief(ws, n)
    if ws.plan.exists():
        lines += _plan(ws)
    write_text(ws.review, "\n".join(lines).rstrip() + "\n")


__all__ = ["MOMENTS", "write_review"]
