"""Creating episodes from a local PDF."""
import re

import pytest
from sqlalchemy import select

from andsoforth.config import load_config
from andsoforth.db import session_scope
from andsoforth.episodes import EpisodeInputError, check_pdf, create_episode
from andsoforth.models import Channel, Episode, Source
from andsoforth.pipeline.runner import load_settings
from andsoforth.pipeline.workspace import Workspace, make_episode_id, slugify
from andsoforth.settings import REPO_ROOT

CONFIG = load_config(REPO_ROOT / "config")


def make_pdf(folder, name="chinchilla.pdf", content=b"%PDF-1.7 test"):
    path = folder / name
    path.write_bytes(content)
    return path


def test_check_pdf(tmp_path):
    assert check_pdf(make_pdf(tmp_path)).name == "chinchilla.pdf"
    with pytest.raises(EpisodeInputError, match="PDF not found"):
        check_pdf(tmp_path / "missing.pdf")
    with pytest.raises(EpisodeInputError, match="not a PDF file"):
        check_pdf("https://arxiv.org/abs/2203.15556")
    with pytest.raises(EpisodeInputError, match="does not look like a PDF"):
        check_pdf(make_pdf(tmp_path, "fake.pdf", b"<html>"))


def test_episode_id_is_readable():
    assert re.fullmatch(r"\d{8}-chinchilla-paper-[0-9a-f]{4}", make_episode_id("Chinchilla Paper"))
    assert slugify("Über-Training: the Model!") == "uber-training-the-model"


def test_create_with_sibling_note(committed_db, tmp_path):
    pdf = make_pdf(tmp_path)
    pdf.with_suffix(".txt").write_text("Focus on the method.\n", encoding="utf-8")
    data_dir = tmp_path / "data"

    eid = create_episode(pdf, config=CONFIG, engine=committed_db, data_dir=data_dir)

    assert "-chinchilla-" in eid
    ws = Workspace(data_dir, eid)
    assert (ws.input_dir / "chinchilla.pdf").read_bytes() == b"%PDF-1.7 test"
    settings = load_settings(ws)
    assert settings.channel == "ml" and settings.profile == "standard"
    assert settings.minutes == 15 and settings.listener == "expert" and settings.banter == "playful"
    assert settings.director_note == "Focus on the method."
    assert settings.sources[0].kind == "pdf" and settings.sources[0].path == "input/chinchilla.pdf"

    with session_scope(committed_db) as s:
        ep = s.get(Episode, eid)
        assert ep.status == "new" and ep.profile == "standard"
        assert ep.director_note == "Focus on the method."
        src = s.scalars(select(Source)).one()
        assert src.kind == "pdf" and src.path == f"episodes/{eid}/input/chinchilla.pdf"
        ch = s.scalars(select(Channel)).one()
        assert ch.slug == "ml" and ch.feed_title.startswith("and so on")


def test_create_with_overrides(committed_db, tmp_path):
    eid = create_episode(make_pdf(tmp_path), config=CONFIG, engine=committed_db, data_dir=tmp_path / "d",
                         profile="briefing", banter="off", cold_open=False, note="Be brief.")
    settings = load_settings(Workspace(tmp_path / "d", eid))
    assert settings.minutes == 8 and settings.banter == "off" and settings.cold_open is False
    assert settings.director_note == "Be brief."


def test_channel_sync_is_idempotent(committed_db, tmp_path):
    pdf = make_pdf(tmp_path)
    create_episode(pdf, config=CONFIG, engine=committed_db, data_dir=tmp_path / "d")
    create_episode(pdf, config=CONFIG, engine=committed_db, data_dir=tmp_path / "d")
    with session_scope(committed_db) as s:
        assert len(s.scalars(select(Channel)).all()) == 1
        assert len(s.scalars(select(Episode)).all()) == 2


def test_unknown_profile_and_channel_leave_nothing_behind(committed_db, tmp_path):
    pdf = make_pdf(tmp_path)
    data_dir = tmp_path / "d"
    with pytest.raises(EpisodeInputError, match="unknown profile"):
        create_episode(pdf, config=CONFIG, engine=committed_db, data_dir=data_dir, profile="x")
    with pytest.raises(EpisodeInputError, match="unknown channel"):
        create_episode(pdf, config=CONFIG, engine=committed_db, data_dir=data_dir, channel="bio")
    assert not (data_dir / "episodes").exists() or not any((data_dir / "episodes").iterdir())
