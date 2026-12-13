"""Step 0: preparation (SPEC 4, step 0).

1. Mistral OCR on the PDF. The raw response is saved first (00_source/<n>_ocr.json)
   and reused on later runs, so OCR is paid once.
2. The Markdown is split by headings into main text, appendix and references.
   Nothing is deleted. Page markers (<!-- page N -->) stay for locating facts.
3. Metadata (title, authors, year, identifiers) from the first pages with one
   small LLM call; arXiv ID and DOI are cross-checked against the text.

Outputs: 00_source/<n>.md (three labelled parts) and 00_meta.json.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel, Field

from ..db import session_scope
from ..llm import chat_json
from ..models import Episode, Source
from ..prompting import render
from .runner import RunContext
from .workspace import read_json, write_json, write_text

PARTS = ("main", "appendix", "references")
PART_MARKER = "<!-- andsoforth:part {} -->"
_PART_RE = re.compile(r"^<!-- andsoforth:part (main|appendix|references) -->$", re.MULTILINE)

METADATA_CHARS = 8000          # first pages for the metadata call
LONG_MAIN_TEXT_CHARS = 150_000  # warn: may need splitting by chapter (SPEC 4, step 0)

_REFERENCES = re.compile(r"^(references|bibliography|literature cited|works cited|reference list)$")
_APPENDIX = re.compile(r"^(appendix|appendices|supplementary|supplemental)\b")
_NUMBERING = re.compile(r"^(?:[0-9]+(?:\.[0-9]+)*|[ivxlc]+)\.?\s+", re.IGNORECASE)
# The stamp arXiv prints in the margin of page 1: "arXiv:2203.15556v1 [cs.CL] 29 Mar 2022"
_ARXIV_STAMP = re.compile(r"arXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?)\s*\[[A-Za-z\-.]+\]")


# --- splitting ---------------------------------------------------------------

@dataclass
class Split:
    parts: dict[str, str]
    headings: list[dict] = field(default_factory=list)  # {"text", "part"}
    warnings: list[str] = field(default_factory=list)


def _heading_text(line: str) -> str | None:
    """The text of a heading line, or None. Markdown headings and lines that are
    only bold (OCR sometimes renders headings as **References**)."""
    stripped = line.strip()
    if stripped.startswith("#"):
        return stripped.lstrip("#").strip().strip("*").strip()
    m = re.fullmatch(r"\*\*(.{1,80})\*\*", stripped)
    return m.group(1).strip() if m else None


def _normalise(heading: str) -> str:
    text = _NUMBERING.sub("", heading.strip())
    return re.sub(r"[\s:.]+$", "", text).lower()


def split_markdown(markdown: str) -> Split:
    """Assign every line to main, appendix or references.

    - A references heading switches to references.
    - An explicit appendix/supplementary heading switches to appendix.
    - After the references, any new heading starts the appendix (lettered
      appendix sections like "A Training details" usually follow them).
    """
    lines = markdown.splitlines()
    buckets: dict[str, list[str]] = {p: [] for p in PARTS}
    headings: list[dict] = []
    mode = "main"
    found_refs = found_appendix = False

    for line in lines:
        heading = _heading_text(line)
        if heading:
            norm = _normalise(heading)
            if _REFERENCES.match(norm):
                mode, found_refs = "references", True
            elif _APPENDIX.match(norm) or mode == "references":
                mode, found_appendix = "appendix", True
            headings.append({"text": heading, "part": mode})
        buckets[mode].append(line)

    parts = {p: "\n".join(buckets[p]).strip() for p in PARTS}
    warnings = []
    if not found_refs and not found_appendix:
        warnings.append(
            "No appendix or references heading found: everything is kept as main text. "
            "The brief may treat references as part of the paper."
        )
    elif not found_refs:
        warnings.append("No references heading found: references may be inside the main text or appendix.")
    if len(parts["main"]) > LONG_MAIN_TEXT_CHARS:
        warnings.append(
            f"Main text is very long ({len(parts['main']):,} characters). Splitting by chapter "
            "(SPEC 4, step 0) is not built yet."
        )
    return Split(parts=parts, headings=headings, warnings=warnings)


def pages_to_markdown(ocr: dict) -> str:
    pages = sorted(ocr.get("pages") or [], key=lambda p: p.get("index", 0))
    if not pages:
        raise ValueError("OCR returned no pages")
    chunks = [f"<!-- page {p.get('index', i) + 1} -->\n{(p.get('markdown') or '').strip()}"
              for i, p in enumerate(pages)]
    return "\n\n".join(chunks)


def render_source(split: Split) -> str:
    out = []
    for part in PARTS:
        out.append(PART_MARKER.format(part))
        out.append(split.parts[part] or "(empty)")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


@dataclass(frozen=True)
class SourceParts:
    main: str
    appendix: str
    references: str


def load_source(path: Path) -> SourceParts:
    """Read 00_source/<n>.md back into its three parts (for steps 1 to 5)."""
    text = path.read_text(encoding="utf-8")
    pieces = _PART_RE.split(text)
    found = dict(zip(pieces[1::2], (p.strip() for p in pieces[2::2]), strict=True))
    clean = {k: ("" if v == "(empty)" else v) for k, v in found.items()}
    return SourceParts(**{p: clean.get(p, "") for p in PARTS})


# --- metadata ----------------------------------------------------------------

class SourceMetadata(BaseModel):
    title: str | None = Field(description="Title exactly as printed, or null")
    authors: list[str] = Field(description="Author names in printed order")
    year: int | None = Field(description="Year of publication if printed, else null")
    venue: str | None = Field(description="Journal, conference or preprint server if printed, else null")
    doi: str | None = Field(description="DOI if printed, without URL prefix, else null")
    arxiv_id: str | None = Field(description="arXiv identifier if printed, without 'arXiv:', else null")
    url: str | None = Field(description="The document's own URL if printed, else null")


def _cross_check(meta: SourceMetadata, first_pages: str) -> tuple[SourceMetadata, list[str]]:
    """Check identifiers against the first pages (the text the model saw).

    Only the arXiv stamp ("arXiv:2203.15556v1 [cs.CL] 29 Mar 2022") is
    unambiguous enough to fill in by regex. Any other ID the model gives
    must appear on the first pages, or it is dropped. The rest of the paper
    is never searched: the references are full of other papers' DOIs and
    arXiv IDs.
    """
    warnings = []
    update = {}
    stamp = _ARXIV_STAMP.search(first_pages)
    if stamp and meta.arxiv_id != stamp.group(1):
        if meta.arxiv_id:
            warnings.append(f"arXiv ID from the model ({meta.arxiv_id}) differs from the arXiv stamp ({stamp.group(1)}); using the stamp.")
        update["arxiv_id"] = stamp.group(1)
    elif not stamp and meta.arxiv_id and meta.arxiv_id not in first_pages:
        warnings.append(f"arXiv ID {meta.arxiv_id} is not on the first pages; dropped.")
        update["arxiv_id"] = None
    if meta.doi and meta.doi not in first_pages:
        warnings.append(f"DOI {meta.doi} is not on the first pages; dropped.")
        update["doi"] = None
    if not meta.title:
        warnings.append("No title found on the first pages.")
    return meta.model_copy(update=update), warnings


def _url_for(meta: SourceMetadata) -> str | None:
    if meta.url:
        return meta.url
    if meta.arxiv_id:
        return f"https://arxiv.org/abs/{meta.arxiv_id}"
    if meta.doi:
        return f"https://doi.org/{meta.doi}"
    return None


# --- the step ------------------------------------------------------------------

def run(ctx: RunContext) -> None:
    cfg = ctx.config.pipeline
    sources_meta = []

    for src in ctx.settings.sources:
        n = src.position
        if src.kind != "pdf" or not src.path:
            raise ValueError(f"source {n}: only local PDFs are supported (got {src.kind})")

        raw_path = ctx.ws.ocr_raw(n)
        if raw_path.exists():
            ctx.say(f"  source {n}: OCR result found, reused")
            ocr = read_json(raw_path)
        else:
            pdf = (ctx.ws.root / src.path).read_bytes()
            ctx.say(f"  source {n}: OCR ({len(pdf) / 1e6:.1f} MB)")
            ocr = ctx.client.ocr(pdf, cfg.ocr.model)
            write_json(raw_path, ocr)  # paid result: save before anything else

        markdown = pages_to_markdown(ocr)
        split = split_markdown(markdown)

        first_pages = markdown[:METADATA_CHARS]
        meta = chat_json(
            ctx.client, SourceMetadata,
            render("metadata", text=first_pages),
            step="metadata", model=cfg.model_for("metadata"),
            temperature=cfg.temperature_for("metadata"), log=ctx.log,
            label=f"source {n}", max_retries=cfg.llm.max_validation_retries,
        )
        meta, meta_warnings = _cross_check(meta, first_pages)
        url = _url_for(meta)

        pages = len(ocr.get("pages") or [])
        usage = ocr.get("usage_info") or {}
        sources_meta.append({
            "n": n,
            **meta.model_dump(),
            "url": url,
            "pdf": src.path,
            "ocr_model": ocr.get("model", cfg.ocr.model),
            "pages": pages,
            "pages_billed": usage.get("pages_processed", pages),
            "chars": {p: len(split.parts[p]) for p in PARTS},
            "headings": split.headings,
            "warnings": split.warnings + meta_warnings,
        })
        for w in split.warnings + meta_warnings:
            ctx.say(f"  warning: {w}")

        with session_scope(ctx.engine) as s:
            row = s.query(Source).filter_by(episode_id=ctx.ws.id, position=n).one()
            row.title, row.authors, row.year = meta.title, meta.authors, meta.year
            row.doi, row.arxiv_id, row.url = meta.doi, meta.arxiv_id, url
            if n == 1 and meta.title:
                s.get(Episode, ctx.ws.id).title = meta.title

        write_text(ctx.ws.source_md(n), render_source(split))

    # 00_meta.json last: together with the .md files it marks the step as done.
    write_json(ctx.ws.meta, {"sources": sources_meta})
