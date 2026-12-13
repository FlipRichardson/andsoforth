"""A channel is a podcast series with its own feed, cover and memory.

`config/channels/<slug>.yaml` is the source of truth; the row is synced
from it so episodes can reference the channel by foreign key.
"""
from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, created_at_column


class Channel(Base):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    color: Mapped[str] = mapped_column(String(7))  # "#RRGGBB"
    default_profile: Mapped[str] = mapped_column(String(64))
    feed_title: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at_column()
