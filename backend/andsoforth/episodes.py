"""Creating episodes from a local PDF: channel sync, folder and DB rows.

Input is a PDF file only (SPEC 4, step 0). Metadata such as title,
authors, an arXiv ID or a DOI are read from the document in step 0.
"""
import shutil
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Engine, select

from .config import Config
from .db import session_scope
from .models import Channel, Episode, Source
from .pipeline.settings import EpisodeSettings, SourceInput
from .pipeline.workspace import Workspace, make_episode_id, write_json


class EpisodeInputError(ValueError):
    pass


def check_pdf(value: str | Path) -> Path:
    path = Path(value)
    if path.suffix.lower() != ".pdf":
        raise EpisodeInputError(f"not a PDF file: {value}")
    if not path.is_file():
        raise EpisodeInputError(f"PDF not found: {value}")
    if path.read_bytes()[:5] != b"%PDF-":
        raise EpisodeInputError(f"file does not look like a PDF: {value}")
    return path.resolve()


def sync_channel(engine: Engine, config: Config, slug: str) -> int:
    """Upsert the channel row from config/channels/<slug>.yaml; returns its id."""
    if slug not in config.channels:
        raise EpisodeInputError(f"unknown channel {slug!r} (known: {', '.join(config.channels)})")
    cc = config.channels[slug]
    with session_scope(engine) as s:
        ch = s.scalars(select(Channel).where(Channel.slug == slug)).one_or_none()
        if ch is None:
            ch = Channel(slug=slug)
            s.add(ch)
        ch.name, ch.color = cc.name, cc.color
        ch.default_profile, ch.feed_title = cc.default_profile, cc.feed_title
        s.flush()
        return ch.id


def _director_note(note: str | None, note_file: Path | None, pdf: Path) -> str | None:
    if note:
        return note.strip()
    if note_file:
        return note_file.read_text(encoding="utf-8").strip() or None
    sibling = pdf.with_suffix(".txt")  # inbox convention: <name>.txt next to <name>.pdf
    if sibling.is_file():
        return sibling.read_text(encoding="utf-8").strip() or None
    return None


def create_episode(
    pdf: str | Path,
    *,
    config: Config,
    engine: Engine,
    data_dir: Path,
    channel: str | None = None,
    profile: str | None = None,
    note: str | None = None,
    note_file: Path | None = None,
    listener: str | None = None,
    banter: str | None = None,
    cold_open: bool | None = None,
    minutes: int | None = None,
) -> str:
    pdf_path = check_pdf(pdf)
    if channel is None:
        if len(config.channels) != 1:
            raise EpisodeInputError(f"choose a channel with --channel ({', '.join(config.channels)})")
        channel = next(iter(config.channels))
    channel_id = sync_channel(engine, config, channel)

    profile = profile or config.channels[channel].default_profile
    if profile not in config.profiles.profiles:
        raise EpisodeInputError(f"unknown profile {profile!r} (known: {', '.join(config.profiles.profiles)})")
    prof = config.profiles.profiles[profile]
    if prof.cast != "duo":
        raise EpisodeInputError(f"cast {prof.cast!r} comes in milestone 5; milestone 1 runs only 'duo'")

    episode_id = make_episode_id(pdf_path.stem)
    ws = Workspace(data_dir, episode_id)
    ws.create()
    try:
        target = ws.input_dir / pdf_path.name
        shutil.copy2(pdf_path, target)
        src = SourceInput(position=1, kind="pdf", path=target.relative_to(ws.root).as_posix())

        settings = EpisodeSettings.model_validate({
            "id": episode_id,
            "channel": channel,
            "profile": profile,
            "minutes": minutes or prof.minutes,
            "listener": listener or prof.listener,
            "banter": banter or prof.banter,
            "cold_open": prof.cold_open if cold_open is None else cold_open,
            "cast": prof.cast,
            "arc": prof.arc,
            "profile_notes": prof.notes,
            "director_note": _director_note(note, note_file, pdf_path),
            "sources": [src],
            "created_at": datetime.now(UTC),
        })
        write_json(ws.settings_file, settings)

        with session_scope(engine) as s:
            s.add(Episode(
                id=episode_id, channel_id=channel_id, profile=profile, cast=settings.cast,
                banter=settings.banter, cold_open=settings.cold_open,
                director_note=settings.director_note,
            ))
            s.flush()
            s.add(Source(episode_id=episode_id, position=1, kind="pdf",
                         path=target.relative_to(data_dir).as_posix()))
    except BaseException:
        # No half-created episodes: remove the folder if anything failed.
        shutil.rmtree(ws.root, ignore_errors=True)
        raise
    return episode_id
