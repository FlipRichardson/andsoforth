"""Creating episodes from a PDF or an arXiv link."""
import re

import pytest
from sqlalchemy import select

from andsoforth.config import load_config
from andsoforth.db import session_scope
from andsoforth.episodes import EpisodeInputError, create_episode, parse_source
from andsoforth.models import Channel, Episode, Source
from andsoforth.pipeline.runner import load_settings
from andsoforth.pipeline.workspace import Workspace, make_episode_id, slugify
from andsoforth.settings import REPO_ROOT

CONFIG = load_config(REPO_ROOT / "config")


@pytest.mark.parametrize("value,arxiv_id", [
    ("https://arxiv.org/abs/2203.15556", "2203.15556"),
    ("https://arxiv.org/pdf/2203.15556v1", "2203.15556v1"),
    ("http://arxiv.org/pdf/1502.03167.pdf", "1502.03167"),
    ("arXiv:2203.15556", "2203.15556"),
    ("1502.03167", "1502.03167"),
    ("hep-th/9901001", "hep-th/9901001"),
])
def test_parse_arxiv(value, arxiv_id):
    spec = parse_source(value)
    assert spec.kind == "arxiv" and spec.arxiv_id == arxiv_id
    assert spec.url == f"https://arxiv.org/abs/{arxiv_id}"


def test_parse_pdf_and_errors(tmp_path):
    pdf = tmp_path / "Chinchilla Paper.pdf"
    pdf.write_bytes(b"%PDF-1.7")
    assert parse_source(str(pdf)).kind == "pdf"
    with pytest.raises(EpisodeInputError, match="PDF not found"):
        parse_source(str(tmp_path / "missing.pdf"))
    with pytest.raises(EpisodeInputError, match="not a PDF"):
        parse_source("https://example.com/paper")


def test_episode_id_is_readable():
    assert re.fullmatch(r"\d{8}-chinchilla-paper-[0-9a-f]{4}", make_episode_id("Chinchilla Paper"))
    assert slugify("Über-Training: the Model!") == "uber-training-the-model"


def test_create_from_pdf_with_sibling_note(committed_db, tmp_path):
    pdf = tmp_path / "chinchilla.pdf"
    pdf.write_bytes(b"%PDF-1.7 test")
    pdf.with_suffix(".txt").write_text("Focus on the method.\n", encoding="utf-8")
    data_dir = tmp_path / "data"

    eid = create_episode(str(pdf), config=CONFIG, engine=committed_db, data_dir=data_dir)

    ws = Workspace(data_dir, eid)
    assert (ws.input_dir / "chinchilla.pdf").read_bytes() == b"%PDF-1.7 test"
    settings = load_settings(ws)
    assert settings.channel == "ml" and settings.profile == "standard"
    assert settings.minutes == 15 and settings.listener == "expert" and settings.banter == "playful"
    assert settings.director_note == "Focus on the method."
    assert settings.sources[0].path == "input/chinchilla.pdf"

    with session_scope(committed_db) as s:
        ep = s.get(Episode, eid)
        assert ep.status == "new" and ep.profile == "standard"
        assert ep.director_note == "Focus on the method."
        src = s.scalars(select(Source)).one()
        assert src.kind == "pdf" and src.path == f"episodes/{eid}/input/chinchilla.pdf"
        ch = s.scalars(select(Channel)).one()
        assert ch.slug == "ml" and ch.feed_title.startswith("and so on")


def test_create_from_arxiv_with_overrides(committed_db, tmp_path):
    eid = create_episode("arXiv:2203.15556", config=CONFIG, engine=committed_db, data_dir=tmp_path,
                         profile="briefing", banter="off", cold_open=False, note="Be brief.")
    assert "-2203-15556-" in eid
    settings = load_settings(Workspace(tmp_path, eid))
    assert settings.minutes == 8 and settings.banter == "off" and settings.cold_open is False
    assert settings.sources[0].kind == "arxiv" and settings.sources[0].path is None
    assert settings.director_note == "Be brief."


def test_channel_sync_is_idempotent(committed_db, tmp_path):
    create_episode("1502.03167", config=CONFIG, engine=committed_db, data_dir=tmp_path)
    create_episode("2203.15556", config=CONFIG, engine=committed_db, data_dir=tmp_path)
    with session_scope(committed_db) as s:
        assert len(s.scalars(select(Channel)).all()) == 1
        assert len(s.scalars(select(Episode)).all()) == 2


def test_unknown_profile_and_channel(committed_db, tmp_path):
    with pytest.raises(EpisodeInputError, match="unknown profile"):
        create_episode("1502.03167", config=CONFIG, engine=committed_db, data_dir=tmp_path, profile="x")
    with pytest.raises(EpisodeInputError, match="unknown channel"):
        create_episode("1502.03167", config=CONFIG, engine=committed_db, data_dir=tmp_path, channel="bio")
    assert not (tmp_path / "episodes").exists() or not any((tmp_path / "episodes").iterdir())
