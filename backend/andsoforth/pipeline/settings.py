"""What an episode was asked to be: written once to episode.json at creation.

The resolved profile is copied in, so later edits to config/profiles.yaml
do not change an episode halfway through. The DB columns mirror the main
fields for status views; the steps read this file.
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from ..config import Banter, Cast, ListenerMode


class SourceInput(BaseModel):
    position: int
    kind: Literal["pdf", "arxiv", "text"]
    path: str | None = None       # relative to the episode folder (input/...)
    url: str | None = None
    arxiv_id: str | None = None


class EpisodeSettings(BaseModel):
    id: str
    channel: str
    profile: str
    minutes: int
    listener: ListenerMode
    banter: Banter
    cold_open: bool
    cast: Cast
    arc: dict[str, int]
    profile_notes: str = ""
    director_note: str | None = None
    sources: list[SourceInput] = Field(min_length=1)
    created_at: datetime

    @property
    def source_numbers(self) -> list[int]:
        return [s.position for s in self.sources]
