"""The episode folder data/episodes/<id>/ and safe file writes.

Every step writes its outputs atomically (temp file + rename), so an
interrupted run never leaves a half-written file that would count as done.
"""
import json
import os
import re
import secrets
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_json(path: Path, data: Any) -> None:
    if isinstance(data, BaseModel):
        data = data.model_dump(mode="json")
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def slugify(text: str, max_len: int = 40) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:max_len].rstrip("-") or "episode"


def make_episode_id(name: str, now: datetime | None = None) -> str:
    """Readable ID and folder name: 20261213-chinchilla-3f2a (SPEC 9)."""
    now = now or datetime.now()
    return f"{now:%Y%m%d}-{slugify(name)}-{secrets.token_hex(2)}"


class Workspace:
    """Paths of one episode. File names follow SPEC section 4."""

    def __init__(self, data_dir: Path, episode_id: str):
        self.id = episode_id
        self.root = data_dir / "episodes" / episode_id

    # inputs and bookkeeping
    @property
    def settings_file(self) -> Path:
        return self.root / "episode.json"

    @property
    def input_dir(self) -> Path:
        return self.root / "input"

    @property
    def llm_log_dir(self) -> Path:
        return self.root / "llm_log"

    @property
    def error_log(self) -> Path:
        return self.root / "error.log"

    # step 0
    @property
    def source_dir(self) -> Path:
        return self.root / "00_source"

    def source_md(self, n: int) -> Path:
        return self.source_dir / f"{n}.md"

    def ocr_raw(self, n: int) -> Path:
        return self.source_dir / f"{n}_ocr.json"

    @property
    def meta(self) -> Path:
        return self.root / "00_meta.json"

    # steps 1 to 5
    def brief(self, n: int) -> Path:
        return self.root / f"01_brief_{n}.json"

    @property
    def plan(self) -> Path:
        return self.root / "02_plan.json"

    @property
    def segments_dir(self) -> Path:
        """Step 3 keeps each finished segment here, so paid segments survive an interruption."""
        return self.root / "03_segments"

    @property
    def dialogue(self) -> Path:
        return self.root / "03_dialogue.json"

    @property
    def editor_notes(self) -> Path:
        """Step 4, pass 1: the editor's notes on the whole script."""
        return self.root / "04_notes.json"

    @property
    def edited_segments_dir(self) -> Path:
        """Step 4, pass 2: each rewritten segment, so paid segments survive an interruption."""
        return self.root / "04_segments"

    @property
    def edited(self) -> Path:
        return self.root / "04_edited.json"

    @property
    def factcheck(self) -> Path:
        return self.root / "05_factcheck.json"

    @property
    def script(self) -> Path:
        return self.root / "05_script.json"

    @property
    def review(self) -> Path:
        return self.root / "review.md"

    def create(self) -> None:
        self.root.mkdir(parents=True, exist_ok=False)
        self.input_dir.mkdir()
