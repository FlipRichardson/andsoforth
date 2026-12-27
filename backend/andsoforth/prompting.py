"""Prompt files in andsoforth/prompts/: versioned like code.

Format of a prompt file:

    # <name>: one-line purpose
    Description for humans (not sent to the model).

    === system ===
    Jinja template for the system message
    === user ===
    Jinja template for the user message

Context goes into XML tags (<paper>, <brief>, ...). Undefined variables are
errors, so a renamed variable cannot silently produce an empty prompt.
"""
import re
from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, StrictUndefined

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
_MARKER = re.compile(r"^=== (system|user) ===\s*$", re.MULTILINE)
_VERSION = re.compile(r"^Version\s+([0-9.]+)", re.MULTILINE)

_env = Environment(undefined=StrictUndefined, keep_trailing_newline=False, autoescape=False)


class PromptError(ValueError):
    pass


@lru_cache
def version(name: str) -> str:
    """The prompt file's version, from its "Version X.Y" line. Prompts are code, so
    which version wrote a script is part of the record (see prompt_versions.json)."""
    path = PROMPTS_DIR / f"{name}.md"
    if not path.is_file():
        raise PromptError(f"prompt file not found: {path}")
    found = _VERSION.search(path.read_text(encoding="utf-8").split("=== system ===")[0])
    return found.group(1) if found else "unversioned"


@lru_cache
def _load(name: str) -> dict[str, str]:
    path = PROMPTS_DIR / f"{name}.md"
    if not path.is_file():
        raise PromptError(f"prompt file not found: {path}")
    text = path.read_text(encoding="utf-8")
    parts = _MARKER.split(text)
    # parts = [description, "system", body, "user", body]
    sections = dict(zip(parts[1::2], parts[2::2], strict=True))
    if set(sections) != {"system", "user"}:
        raise PromptError(f"{path.name} needs exactly one '=== system ===' and one '=== user ===' section")
    return {k: v.strip() for k, v in sections.items()}


def render(name: str, **context) -> list[dict[str, str]]:
    """Messages for chat_json: [system, user].

    _load is cached per process, so every call in one run uses the file as it was
    when that prompt was first rendered: editing a prompt mid-run cannot produce a
    script with two versions in it.
    """
    sections = _load(name)
    return [
        {"role": "system", "content": _env.from_string(sections["system"]).render(**context).strip()},
        {"role": "user", "content": _env.from_string(sections["user"]).render(**context).strip()},
    ]
