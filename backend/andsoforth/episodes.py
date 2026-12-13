"""Creating episodes: source detection, channel sync, folder and DB rows."""
import re
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Engine, select

from .config import Config
from .db import session_scope
from .models import Channel, Episode, Source
from .pipeline.settings import EpisodeSettings, SourceInput
from .pipeline.workspace import Workspace, make_episode_id, write_json

_ARXIV_NEW = r"\d{4}\.\d{4,5}(?:v\d+)?"
_ARXIV_OLD = r"[a-z\-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?"
_ARXIV_RE = re.compile(
    rf"^(?:https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/|arxiv:)?(?P<id>{_ARXIV_NEW}|{_ARXIV_OLD})(?:\.pdf)?/?$",
    re.IGNORECASE,
)


class EpisodeInputError(ValueError):
    pass


@dataclass(frozen=True)
class SourceSpec:
    kind: str
    path: Path | None = None
    arxiv_id: str | None = None

    @property
    def name(self) -> str:
        """Used for the episode ID until the real title is known."""
        if self.arxiv_id:
            return self.arxiv_id.split("v")[0] if "/" not in self.arxiv_id else self.arxiv_id
        return self.path.stem if self.path else "episode"

    @property
    def url(self) -> str | None:
        return f"https://arxiv.org/abs/{self.arxiv_id}" if self.arxiv_id else None


def parse_source(value: str) -> SourceSpec:
    """A local PDF path, an arXiv URL, `arXiv:ID` or a bare arXiv ID."""
    value = value.strip()
    match = _ARXIV_RE.match(value)
    path = Path(value)
    if path.suffix.lower() == ".pdf" and path.is_file():
        return SourceSpec(kind="pdf", path=path.resolve())
    if match:
        return SourceSpec(kind="arxiv", arxiv_id=match.group("id"))
    if path.suffix.lower() == ".pdf":
        raise EpisodeInputError(f"PDF not found: {value}")
    raise EpisodeInputError(f"not a PDF file or arXiv link/ID: {value}")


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


def _director_note(note: str | None, note_file: Path | None, spec: SourceSpec) -> str | None:
    if note:
        return note.strip()
    if note_file:
        return note_file.read_text(encoding="utf-8").strip() or None
    if spec.path:  # inbox convention: <name>.txt next to <name>.pdf
        sibling = spec.path.with_suffix(".txt")
        if sibling.is_file():
            return sibling.read_text(encoding="utf-8").strip() or None
    return None


def create_episode(
    source: str,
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
    spec = parse_source(source)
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

    episode_id = make_episode_id(spec.name)
    ws = Workspace(data_dir, episode_id)
    ws.create()
    try:
        src = SourceInput(position=1, kind=spec.kind, url=spec.url, arxiv_id=spec.arxiv_id)
        if spec.path:
            target = ws.input_dir / spec.path.name
            shutil.copy2(spec.path, target)
            src.path = target.relative_to(ws.root).as_posix()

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
            "director_note": _director_note(note, note_file, spec),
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
            s.add(Source(
                episode_id=episode_id, position=1, kind=spec.kind, url=spec.url,
                arxiv_id=spec.arxiv_id,
                path=(ws.root / src.path).relative_to(data_dir).as_posix() if src.path else None,
            ))
    except BaseException:
        # No half-created episodes: remove the folder if anything failed.
        shutil.rmtree(ws.root, ignore_errors=True)
        raise
    return episode_id
