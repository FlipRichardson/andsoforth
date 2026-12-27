"""The resumable runner with dummy steps (no LLM involved)."""
import threading

import pytest
from sqlalchemy import text

from andsoforth.config import load_config
from andsoforth.db import session_scope
from andsoforth.episodes import create_episode
from andsoforth.llm import FakeMistralClient
from andsoforth.models import Episode
from andsoforth.pipeline.runner import EpisodeBusyError, RunError, Step, run_episode
from andsoforth.pipeline.workspace import write_text
from andsoforth.settings import REPO_ROOT

CONFIG = load_config(REPO_ROOT / "config")


class Dummy:
    """Six steps that each write <n>.out; any step can be told to fail once."""

    def __init__(self):
        self.calls: list[int] = []
        self.fail_at: set[int] = set()

    def steps(self) -> list[Step]:
        def make(n):
            def run(ctx):
                self.calls.append(n)
                if n in self.fail_at:
                    self.fail_at.discard(n)
                    raise ValueError(f"boom in {n}")
                write_text(ctx.ws.root / f"{n}.out", f"step {n}")
            return Step(n, f"s{n}", lambda ws, s, n=n: [ws.root / f"{n}.out"], run)
        return [make(n) for n in range(6)]


@pytest.fixture
def episode(committed_db, tmp_path):
    pdf = tmp_path / "paper.pdf"
    pdf.write_bytes(b"%PDF-1.7")
    return create_episode(pdf, config=CONFIG, engine=committed_db, data_dir=tmp_path)


def _run(eid, dummy, data_dir, engine, **kw):
    run_episode(eid, steps=dummy.steps(), data_dir=data_dir, config=CONFIG,
                client=FakeMistralClient(), engine=engine, say=lambda m: None, **kw)


def _episode(engine, eid) -> Episode:
    with session_scope(engine) as s:
        return s.get(Episode, eid)


def test_full_run_finishes(episode, committed_db, tmp_path):
    d = Dummy()
    _run(episode, d, tmp_path, committed_db)
    assert d.calls == [0, 1, 2, 3, 4, 5]
    ep = _episode(committed_db, episode)
    assert ep.status == "finished" and ep.current_step == 5 and ep.finished_at is not None


def test_failure_is_recorded_and_resume_continues(episode, committed_db, tmp_path):
    d = Dummy()
    d.fail_at = {3}
    with pytest.raises(ValueError):
        _run(episode, d, tmp_path, committed_db)
    ep = _episode(committed_db, episode)
    assert ep.status == "failed" and ep.current_step == 3
    assert ep.error == "step 3 (s3): ValueError: boom in 3"
    log = (tmp_path / "episodes" / episode / "error.log").read_text(encoding="utf-8")
    assert "boom in 3" in log and "Traceback" in log

    d.calls.clear()
    _run(episode, d, tmp_path, committed_db)
    assert d.calls == [3, 4, 5]  # 0 to 2 were done and skipped
    ep = _episode(committed_db, episode)
    assert ep.status == "finished" and ep.error is None


def test_from_step_reruns_that_step_and_later(episode, committed_db, tmp_path):
    d = Dummy()
    _run(episode, d, tmp_path, committed_db)
    first = (tmp_path / "episodes" / episode / "1.out").stat().st_mtime_ns
    d.calls.clear()
    _run(episode, d, tmp_path, committed_db, from_step=2)
    assert d.calls == [2, 3, 4, 5]
    assert (tmp_path / "episodes" / episode / "1.out").stat().st_mtime_ns == first


def test_to_step_stops_without_finishing(episode, committed_db, tmp_path):
    d = Dummy()
    _run(episode, d, tmp_path, committed_db, to_step=2)
    assert d.calls == [0, 1, 2]
    ep = _episode(committed_db, episode)
    assert ep.status == "stopped" and ep.current_step == 2 and ep.finished_at is None


def test_step_that_writes_nothing_is_an_error(episode, committed_db, tmp_path):
    steps = Dummy().steps()
    steps[0] = Step(0, "lazy", lambda ws, s: [ws.root / "never.out"], lambda ctx: None)
    with pytest.raises(RunError, match="without writing"):
        run_episode(episode, steps=steps, data_dir=tmp_path, config=CONFIG,
                    client=FakeMistralClient(), engine=committed_db, say=lambda m: None)


def test_api_failure_in_a_real_step_is_recorded(episode, committed_db, tmp_path):
    from andsoforth.llm import MistralError
    from andsoforth.pipeline.steps import default_steps

    with pytest.raises(MistralError, match="no OCR response"):
        run_episode(episode, steps=default_steps(), data_dir=tmp_path, config=CONFIG,
                    client=FakeMistralClient(), engine=committed_db, say=lambda m: None)
    ep = _episode(committed_db, episode)
    assert ep.status == "failed" and ep.error.startswith("step 0 (prepare): MistralError")


def test_second_run_of_same_episode_is_refused(episode, committed_db, tmp_path):
    with committed_db.connect() as other:
        other.execute(text("SELECT pg_advisory_lock(hashtext(:id))"), {"id": episode})
        try:
            with pytest.raises(EpisodeBusyError):
                _run(episode, Dummy(), tmp_path, committed_db)
        finally:
            other.execute(text("SELECT pg_advisory_unlock(hashtext(:id))"), {"id": episode})
            other.commit()
    _run(episode, Dummy(), tmp_path, committed_db)  # free again


def test_a_partial_step_is_rerun_and_may_not_go_on(episode, committed_db, tmp_path):
    """--max-segments: the step stays open until the whole output is written."""
    whole = {"value": False}
    steps = Dummy().steps()
    calls: list[int] = []

    def run(ctx):
        calls.append(3)
        write_text(ctx.ws.root / "3.out", "partial" if ctx.max_segments else "whole")
        whole["value"] = ctx.max_segments is None

    steps[3] = Step(3, "s3", lambda ws, s: [ws.root / "3.out"], run,
                    complete=lambda ws, s: whole["value"])

    def go(**kw):
        run_episode(episode, steps=steps, data_dir=tmp_path, config=CONFIG,
                    client=FakeMistralClient(), engine=committed_db, say=lambda m: None, **kw)

    with pytest.raises(RunError, match="stop at step 3"):
        go(max_segments=2)                      # refused before anything runs
    assert calls == []

    go(to_step=3, max_segments=2)
    assert calls == [3] and (tmp_path / "episodes" / episode / "3.out").read_text() == "partial"
    assert _episode(committed_db, episode).status == "stopped"

    go()                                        # the partial step is not "done"
    assert calls == [3, 3] and (tmp_path / "episodes" / episode / "3.out").read_text() == "whole"
    assert _episode(committed_db, episode).status == "finished"


def test_from_step_also_clears_steps_this_run_will_not_reach(episode, committed_db, tmp_path):
    """A plan rerun that stops early must not leave later outputs from the old plan."""
    d = Dummy()
    _run(episode, d, tmp_path, committed_db)
    root = tmp_path / "episodes" / episode
    _run(episode, d, tmp_path, committed_db, from_step=2, to_step=2)
    assert [p.name for p in sorted(root.glob("*.out"))] == ["0.out", "1.out", "2.out"]


def test_the_prompt_versions_that_wrote_the_outputs_are_recorded(episode, committed_db, tmp_path):
    """Prompts are code and change between rounds; without this the record is lost."""
    import json
    d = Dummy()
    _run(episode, d, tmp_path, committed_db, to_step=2)
    written = json.loads((tmp_path / "episodes" / episode / "prompt_versions.json").read_text())
    assert sorted(written) == ["brief", "metadata", "plan"]      # steps 0 to 2 only
    assert all(v[0].isdigit() for v in written.values()), written
