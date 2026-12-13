"""Step 0: OCR (fake), splitting, metadata, caching of the paid OCR result."""
import json

import pytest

from andsoforth.config import load_config
from andsoforth.db import session_scope
from andsoforth.episodes import create_episode
from andsoforth.llm import FakeMistralClient
from andsoforth.models import Episode, Source
from andsoforth.pipeline.prepare import load_source, pages_to_markdown, split_markdown
from andsoforth.pipeline.runner import run_episode
from andsoforth.pipeline.steps import default_steps
from andsoforth.pipeline.workspace import Workspace
from andsoforth.settings import REPO_ROOT

CONFIG = load_config(REPO_ROOT / "config")

PAGE_1 = """# Training Compute-Optimal Large Language Models

Jordan Hoffmann*, Sebastian Borgeaud*, Arthur Mensch*

*Equal contributions. DeepMind.

arXiv:2203.15556v1 [cs.CL] 29 Mar 2022

## Abstract

We investigate the optimal model size and number of tokens.

## 1 Introduction

Large models are undertrained."""

PAGE_2 = """## 4 Discussion

Chinchilla uses four times fewer parameters than Gopher.

## References

J. Kaplan et al. Scaling laws for neural language models. 2020.

# A Training dataset

MassiveText details.

## A.1 Data mixture

Some table."""

OCR = {
    "model": "mistral-ocr-2512",
    "pages": [
        {"index": 1, "markdown": PAGE_2},
        {"index": 0, "markdown": PAGE_1},
    ],
    "usage_info": {"pages_processed": 2},
}

META = {
    "title": "Training Compute-Optimal Large Language Models",
    "authors": ["Jordan Hoffmann", "Sebastian Borgeaud", "Arthur Mensch"],
    "year": 2022, "venue": "arXiv", "doi": None, "arxiv_id": "2203.15556v1", "url": None,
}


# --- pure functions ------------------------------------------------------------

def test_pages_are_ordered_and_marked():
    md = pages_to_markdown(OCR)
    assert md.index("<!-- page 1 -->") < md.index("Training Compute-Optimal") < md.index("<!-- page 2 -->")


def test_split_main_references_appendix():
    split = split_markdown(pages_to_markdown(OCR))
    assert "Large models are undertrained" in split.parts["main"]
    assert "Gopher" in split.parts["main"]
    assert split.parts["references"].startswith("## References")
    assert "Kaplan" in split.parts["references"]
    assert "MassiveText" in split.parts["appendix"] and "A.1 Data mixture" in split.parts["appendix"]
    assert split.warnings == []
    assert {"text": "References", "part": "references"} in split.headings
    assert {"text": "A Training dataset", "part": "appendix"} in split.headings


def test_nothing_is_lost():
    md = pages_to_markdown(OCR)
    split = split_markdown(md)
    joined = "\n".join(split.parts[p] for p in ("main", "references", "appendix"))
    assert sorted(joined.split()) == sorted(md.split())


@pytest.mark.parametrize("heading", [
    "## 7 References", "# REFERENCES", "**References**", "## Bibliography", "### VII. References:",
])
def test_reference_heading_variants(heading):
    split = split_markdown(f"## 1 Intro\ntext\n{heading}\n[1] A. Author. 2020.")
    assert "[1] A. Author" in split.parts["references"]


def test_explicit_appendix_before_references():
    md = "## 1 Intro\nmain\n## Appendix A: Proofs\nproof\n## References\n[1] X"
    split = split_markdown(md)
    assert "proof" in split.parts["appendix"]
    assert "[1] X" in split.parts["references"]
    assert "proof" not in split.parts["main"]


def test_lettered_heading_in_main_text_stays_main():
    split = split_markdown("## A Simple Method\nmain idea\n## References\n[1] X")
    assert "main idea" in split.parts["main"]


def test_no_headings_fallback_warns():
    split = split_markdown("Just text\nwithout any headings.")
    assert split.parts["main"] == "Just text\nwithout any headings."
    assert split.parts["appendix"] == split.parts["references"] == ""
    assert "everything is kept as main text" in split.warnings[0]


# --- the step ----------------------------------------------------------------

@pytest.fixture
def episode(committed_db, tmp_path):
    pdf = tmp_path / "chinchilla.pdf"
    pdf.write_bytes(b"%PDF-1.7 fake")
    return create_episode(pdf, config=CONFIG, engine=committed_db, data_dir=tmp_path / "data")


def _run_step0(eid, client, tmp_path, engine):
    run_episode(eid, steps=default_steps(), data_dir=tmp_path / "data", config=CONFIG,
                client=client, engine=engine, to_step=0, say=lambda m: None)


def test_step0_writes_outputs_and_updates_db(episode, committed_db, tmp_path):
    client = FakeMistralClient({"metadata": [META]}, ocr_response=OCR)
    _run_step0(episode, client, tmp_path, committed_db)

    ws = Workspace(tmp_path / "data", episode)
    assert client.ocr_calls == [(len(b"%PDF-1.7 fake"), "mistral-ocr-latest")]
    assert json.loads(ws.ocr_raw(1).read_text(encoding="utf-8"))["model"] == "mistral-ocr-2512"

    parts = load_source(ws.source_md(1))
    assert "Large models are undertrained" in parts.main
    assert "Kaplan" in parts.references
    assert "MassiveText" in parts.appendix

    meta = json.loads(ws.meta.read_text(encoding="utf-8"))["sources"][0]
    assert meta["title"] == META["title"]
    assert meta["arxiv_id"] == "2203.15556v1"
    assert meta["url"] == "https://arxiv.org/abs/2203.15556v1"
    assert meta["pages"] == 2 and meta["pages_billed"] == 2
    assert meta["warnings"] == []

    # the metadata prompt got the first pages inside the XML tag, nothing else
    prompt = client.requests_for("metadata")[0].messages[1]["content"]
    assert prompt.startswith("<document_start>") and "Training Compute-Optimal" in prompt

    with session_scope(committed_db) as s:
        assert s.get(Episode, episode).title == META["title"]
        src = s.query(Source).filter_by(episode_id=episode).one()
        assert src.authors == META["authors"] and src.year == 2022


def test_ocr_is_paid_once(episode, committed_db, tmp_path):
    client = FakeMistralClient({"metadata": [META, META]}, ocr_response=OCR)
    _run_step0(episode, client, tmp_path, committed_db)
    run_episode(episode, steps=default_steps(), data_dir=tmp_path / "data", config=CONFIG,
                client=client, engine=committed_db, from_step=0, to_step=0, say=lambda m: None)
    assert len(client.ocr_calls) == 1  # raw OCR kept across --from-step 0


def test_identifiers_in_references_are_not_taken(episode, committed_db, tmp_path):
    # Regression (Chinchilla run): a DOI from the reference list became the paper's DOI.
    filler = "\n".join(f"Paragraph {i} of the main text." for i in range(400))  # > first pages
    ocr = {"pages": [
        {"index": 0, "markdown": "# A Paper Without Identifiers\n\nAnn Author\n\n## 1 Intro\n" + filler},
        {"index": 1, "markdown": "## References\n\nB. Other. Some work. arXiv:1706.03762 [cs.CL], "
                                 "doi:10.18653/v1/2020.findings-emnlp.301"},
    ]}
    meta = {**META, "title": "A Paper Without Identifiers", "authors": ["Ann Author"],
            "arxiv_id": None, "doi": None}
    client = FakeMistralClient({"metadata": [meta]}, ocr_response=ocr)
    _run_step0(episode, client, tmp_path, committed_db)
    out = json.loads(Workspace(tmp_path / "data", episode).meta.read_text(encoding="utf-8"))["sources"][0]
    assert out["doi"] is None and out["arxiv_id"] is None and out["url"] is None


def test_invented_identifiers_are_dropped(episode, committed_db, tmp_path):
    invented = {**META, "arxiv_id": None, "doi": "10.9999/made.up"}
    client = FakeMistralClient({"metadata": [invented]}, ocr_response=OCR)
    _run_step0(episode, client, tmp_path, committed_db)
    meta = json.loads(Workspace(tmp_path / "data", episode).meta.read_text(encoding="utf-8"))["sources"][0]
    assert meta["doi"] is None
    assert meta["arxiv_id"] == "2203.15556v1"  # found in the text by regex
    assert any("10.9999/made.up" in w for w in meta["warnings"])
