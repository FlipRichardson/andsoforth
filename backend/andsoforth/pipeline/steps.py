"""The registry of pipeline steps 0 to 5 (SPEC 4).

Each step module provides `run(ctx)`; outputs are declared here so the
runner can tell which steps are done. Steps not implemented yet raise.
Scratch files (per-segment results, the editor's notes) are deleted with
--from-step, so a step run again starts fresh.
"""
from pathlib import Path

from . import brief, dialogue, editor, factcheck, plan, prepare
from .runner import RunContext, Step
from .settings import EpisodeSettings
from .workspace import Workspace


def _not_implemented(number: int, name: str):
    def run(ctx: RunContext) -> None:
        raise NotImplementedError(f"step {number} ({name}) is not implemented yet")

    return run


def _outputs_prepare(ws: Workspace, s: EpisodeSettings) -> list[Path]:
    return [ws.meta] + [ws.source_md(n) for n in s.source_numbers]


def _outputs_brief(ws: Workspace, s: EpisodeSettings) -> list[Path]:
    return [ws.brief(n) for n in s.source_numbers]


def default_steps() -> list[Step]:
    return [
        Step(0, "prepare", _outputs_prepare, prepare.run),
        Step(1, "brief", _outputs_brief, brief.run),
        Step(2, "plan", lambda ws, s: [ws.plan], plan.run),
        Step(3, "dialogue", lambda ws, s: [ws.dialogue], dialogue.run,
             scratch=lambda ws, s: [ws.segments_dir],
             complete=lambda ws, s: not dialogue.is_partial(ws.dialogue)),
        Step(4, "editor", lambda ws, s: [ws.edited], editor.run,
             scratch=lambda ws, s: [ws.editor_notes, ws.edited_segments_dir]),
        Step(5, "factcheck", lambda ws, s: [ws.factcheck, ws.script], factcheck.run),
    ]
