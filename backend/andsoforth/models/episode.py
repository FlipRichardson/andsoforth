"""An episode: status and references. All content lives in data/episodes/<id>/."""
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, check_in, created_at_column


class EpisodeStatus(StrEnum):
    NEW = "new"  # created, no step run yet
    RUNNING = "running"
    STOPPED = "stopped"  # halted on request before the final step (--to-step)
    FAILED = "failed"
    FINISHED = "finished"  # every requested step done (milestone 1: through step 5)
    PUBLISHED = "published"  # in the feed (milestone 3)


class Host(StrEnum):
    NORA = "nora"
    THEO = "theo"


class Episode(Base):
    __tablename__ = "episodes"
    __table_args__ = (
        UniqueConstraint("channel_id", "number", name="uq_episodes_channel_number"),
        check_in("status", EpisodeStatus, "status"),
        check_in("signoff_by", Host, "signoff_by"),
        CheckConstraint("current_step BETWEEN 0 AND 8", name="current_step"),
    )

    # Readable ID, also the folder name: 20261213-chinchilla-3f2a
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id", ondelete="RESTRICT"), index=True)
    number: Mapped[int | None] = mapped_column(Integer)  # per channel, assigned when published
    title: Mapped[str | None] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(16), default=EpisodeStatus.NEW, server_default=EpisodeStatus.NEW)
    current_step: Mapped[int | None] = mapped_column(SmallInteger)

    profile: Mapped[str] = mapped_column(String(64))
    cast: Mapped[str] = mapped_column(String(32), default="duo", server_default="duo")
    banter: Mapped[str] = mapped_column(String(16))
    cold_open: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    director_note: Mapped[str | None] = mapped_column(Text)
    signoff_by: Mapped[str | None] = mapped_column(String(8))  # from the plan, see SPEC 4.2

    duration_s: Mapped[float | None] = mapped_column(Float)
    cost_chars: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    created_at: Mapped[datetime] = created_at_column()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)

    sources: Mapped[list["Source"]] = relationship(  # noqa: F821
        back_populates="episode", cascade="all, delete-orphan", order_by="Source.position"
    )
