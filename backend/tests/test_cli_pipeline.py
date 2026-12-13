"""run / resume / status through the CLI, with dummy steps and a fake client."""
import re

import pytest

from andsoforth import cli
from andsoforth.config import get_config
from andsoforth.llm import FakeMistralClient

from .test_runner import Dummy


@pytest.fixture
def dummy(committed_db, monkeypatch):
    d = Dummy()
    monkeypatch.setattr(cli, "make_steps", d.steps)
    monkeypatch.setattr(cli, "make_client", lambda: FakeMistralClient())
    get_config.cache_clear()
    return d


def _episode_id(out: str) -> str:
    return re.search(r"^episode (\S+)$", out, re.M).group(1)


def test_run_status_resume(dummy, capsys, tmp_path):
    pdf = tmp_path / "batchnorm.pdf"
    pdf.write_bytes(b"%PDF-1.7")
    dummy.fail_at = {4}

    assert cli.main(["run", str(pdf), "--channel", "ml", "--profile", "standard"]) == 1
    out = capsys.readouterr().out
    eid = _episode_id(out)
    assert "step 3 (s3): done" in out
    assert f"resume {eid}" in out

    assert cli.main(["status"]) == 0
    listing = capsys.readouterr().out
    assert eid in listing and "failed" in listing

    assert cli.main(["status", eid]) == 0
    detail = capsys.readouterr().out
    assert "ValueError: boom in 4" in detail
    assert "step 3 s3" in detail and "done" in detail

    dummy.calls.clear()
    assert cli.main(["resume", eid]) == 0
    assert dummy.calls == [4, 5]
    assert f"episode {eid}: done through step 5" in capsys.readouterr().out

    dummy.calls.clear()
    assert cli.main(["resume", eid, "--from-step", "5"]) == 0
    assert dummy.calls == [5]


def test_run_refuses_without_key(dummy, monkeypatch, capsys):
    monkeypatch.setenv("MISTRAL_API_KEY", "")
    from andsoforth.settings import get_settings

    get_settings.cache_clear()
    assert cli.main(["run", "paper.pdf"]) == 2
    assert "MISTRAL_API_KEY is not set" in capsys.readouterr().out


def test_run_rejects_non_pdf(dummy, capsys):
    assert cli.main(["run", "https://arxiv.org/abs/2203.15556"]) == 2
    assert "not a PDF file" in capsys.readouterr().out


def test_step_range_is_checked(dummy, capsys):
    with pytest.raises(SystemExit):
        cli.main(["resume", "x", "--from-step", "7"])
