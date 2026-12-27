"""Runs the pipeline steps of one episode, resumably.

A step counts as done when all its output files exist. A run skips done
steps, so after an interruption the next start continues where it
stopped and paid results are reused. `from_step` deletes the outputs of
that step and all later ones first (the llm_log is kept: it is history).
"""
import traceback
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Engine, text

from ..config import Config
from ..db import session_scope
from ..llm import LlmClient, LlmLog
from ..models import Episode, EpisodeStatus
from ..prompting import version as prompt_version
from .settings import EpisodeSettings
from .workspace import Workspace, read_json, write_json

FINAL_STEP = 5  # milestone 1: the script


@dataclass
class RunContext:
    ws: Workspace
    settings: EpisodeSettings
    config: Config
    client: LlmClient
    engine: Engine
    log: LlmLog
    say: Callable[[str], None] = print
    # Only the first N segments of step 3, for cheap prompt iteration (None: all).
    max_segments: int | None = None


@dataclass(frozen=True)
class Step:
    number: int
    name: str
    outputs: Callable[[Workspace, EpisodeSettings], list[Path]]
    run: Callable[[RunContext], None]
    # Extra files/folders deleted with --from-step (e.g. per-segment caches).
    scratch: Callable[[Workspace, EpisodeSettings], list[Path]] = field(
        default=lambda ws, s: []
    )
    # Beyond "the outputs exist": a step that can write a partial output says
    # here whether what is on disk is the whole thing (see --max-segments).
    complete: Callable[[Workspace, EpisodeSettings], bool] = field(
        default=lambda ws, s: True
    )

    def is_done(self, ws: Workspace, settings: EpisodeSettings) -> bool:
        return (all(p.exists() for p in self.outputs(ws, settings))
                and self.complete(ws, settings))


class RunError(RuntimeError):
    pass


class EpisodeBusyError(RunError):
    pass


def load_settings(ws: Workspace) -> EpisodeSettings:
    return EpisodeSettings.model_validate(read_json(ws.settings_file))


def _update(engine: Engine, episode_id: str, **values) -> None:
    with session_scope(engine) as s:
        ep = s.get(Episode, episode_id)
        if ep is None:
            raise RunError(f"episode {episode_id!r} not found in the database")
        for key, value in values.items():
            setattr(ep, key, value)


def _delete(path: Path) -> None:
    if path.is_dir():
        for child in sorted(path.rglob("*"), reverse=True):
            child.unlink() if child.is_file() else child.rmdir()
        path.rmdir()
    elif path.exists():
        path.unlink()


def reset_from(steps: list[Step], ws: Workspace, settings: EpisodeSettings, from_step: int) -> list[Path]:
    removed = []
    for step in steps:
        if step.number >= from_step:
            for path in step.outputs(ws, settings) + step.scratch(ws, settings):
                if path.exists():
                    _delete(path)
                    removed.append(path)
    return removed


def run_episode(
    episode_id: str,
    *,
    steps: list[Step],
    data_dir: Path,
    config: Config,
    client: LlmClient,
    engine: Engine,
    from_step: int | None = None,
    to_step: int = FINAL_STEP,
    max_segments: int | None = None,
    say: Callable[[str], None] = print,
) -> None:
    ws = Workspace(data_dir, episode_id)
    if not ws.settings_file.exists():
        raise RunError(f"no episode folder for {episode_id!r} in {data_dir}")
    settings = load_settings(ws)
    if max_segments is not None and to_step > 3:
        raise RunError("--max-segments writes a partial script, so the run must stop at step 3")
    selected = [s for s in steps if s.number <= to_step]
    if [s.number for s in selected] != list(range(to_step + 1)):
        raise RunError(f"steps 0 to {to_step} must all be registered")

    # One run per episode at a time: a session-level advisory lock, released
    # automatically if the process dies.
    with engine.connect() as lock_conn:
        got = lock_conn.execute(text("SELECT pg_try_advisory_lock(hashtext(:id))"), {"id": episode_id}).scalar()
        if not got:
            raise EpisodeBusyError(f"episode {episode_id!r} is already running")
        try:
            _run_locked(ws, settings, selected, steps, config, client, engine, from_step,
                        to_step, max_segments, say)
        finally:
            lock_conn.execute(text("SELECT pg_advisory_unlock(hashtext(:id))"), {"id": episode_id})
            lock_conn.commit()


# Which prompt version wrote what is on disk. Prompts are code and change between
# runs, so without this the record is lost (docs/iteration-log.md).
STEP_PROMPTS = {0: ["metadata"], 1: ["brief"], 2: ["plan"], 3: ["dialogue"],
                4: ["editor"], 5: ["factcheck"]}


def _record_prompts(ws: Workspace, step: Step) -> None:
    path = ws.root / "prompt_versions.json"
    known = read_json(path) if path.exists() else {}
    for name in STEP_PROMPTS.get(step.number, []):
        known[name] = prompt_version(name)
    write_json(path, known)


def _run_locked(ws, settings, steps, all_steps, config, client, engine, from_step, to_step,
                max_segments, say) -> None:
    # Reset across every step, not only the ones this run will reach: a plan
    # rerun with --to-step 2 must not leave a script written against the old plan.
    if from_step is not None:
        for path in reset_from(all_steps, ws, settings, from_step):
            say(f"removed {path.relative_to(ws.root)}")

    _update(engine, ws.id, status=EpisodeStatus.RUNNING, error=None, finished_at=None)
    ctx = RunContext(ws=ws, settings=settings, config=config, client=client, engine=engine,
                     log=LlmLog(ws.llm_log_dir), say=say, max_segments=max_segments)
    current = None
    try:
        for step in steps:
            current = step
            if step.is_done(ws, settings):
                say(f"step {step.number} ({step.name}): done, skipped")
                continue
            say(f"step {step.number} ({step.name}): running")
            _update(engine, ws.id, current_step=step.number)
            step.run(ctx)
            missing = [p for p in step.outputs(ws, settings) if not p.exists()]
            if missing:
                raise RunError(f"step {step.number} finished without writing {[p.name for p in missing]}")
            _record_prompts(ws, step)
            say(f"step {step.number} ({step.name}): done")
    except BaseException as exc:
        where = f"step {current.number} ({current.name})" if current else "setup"
        kind = "interrupted" if isinstance(exc, KeyboardInterrupt) else f"{type(exc).__name__}: {exc}"
        message = f"{where}: {kind}"
        ws.error_log.parent.mkdir(parents=True, exist_ok=True)
        with ws.error_log.open("a", encoding="utf-8") as fh:
            fh.write(f"--- {datetime.now(UTC).isoformat(timespec='seconds')} {message}\n")
            fh.write("".join(traceback.format_exception(exc)))
        _update(engine, ws.id, status=EpisodeStatus.FAILED, error=message[:4000])
        raise

    if to_step == FINAL_STEP and max_segments is None:
        _update(engine, ws.id, status=EpisodeStatus.FINISHED, current_step=to_step,
                finished_at=datetime.now(UTC))
    else:
        _update(engine, ws.id, status=EpisodeStatus.STOPPED, current_step=to_step)
