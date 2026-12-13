"""A source document of an episode. Several per episode are allowed (list);
milestone 1 builds the single-source case. `position` is the <n> in
00_source/<n>.md and 01_brief_<n>.json.
"""
from enum import StrEnum

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, check_in


class SourceKind(StrEnum):
    PDF = "pdf"
    ARXIV = "arxiv"
    TEXT = "text"


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (
        UniqueConstraint("episode_id", "position", name="uq_sources_episode_position"),
        check_in("kind", SourceKind, "kind"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    episode_id: Mapped[str] = mapped_column(ForeignKey("episodes.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=1)
    kind: Mapped[str] = mapped_column(String(16))

    title: Mapped[str | None] = mapped_column(String(500))
    authors: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    year: Mapped[int | None] = mapped_column(Integer)
    url: Mapped[str | None] = mapped_column(Text)
    doi: Mapped[str | None] = mapped_column(String(200))
    arxiv_id: Mapped[str | None] = mapped_column(String(32))
    path: Mapped[str | None] = mapped_column(Text)  # relative to the data folder

    episode: Mapped["Episode"] = relationship(back_populates="sources")  # noqa: F821
