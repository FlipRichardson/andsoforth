import pytest

from andsoforth.cli import _redact_url, main

from .conftest import FAKE_KEY


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "andsoforth" in capsys.readouterr().out


def test_doctor_reports_unreachable_db_without_leaking_secrets(monkeypatch, capsys):
    # Port 1 refuses immediately; the password must not show up in the output.
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://andsoforth:s3cret-pw@127.0.0.1:1/andsoforth"
    )
    from andsoforth.settings import get_settings

    get_settings.cache_clear()

    code = main(["doctor"])
    out = capsys.readouterr().out

    assert code == 1
    assert "MISTRAL_API_KEY: set" in out
    assert "database: FAILED" in out
    assert FAKE_KEY not in out
    assert "s3cret-pw" not in out


def test_redact_url():
    msg = 'connection to "postgresql://user:pw123@host:5432/db" failed'
    assert "pw123" not in _redact_url(msg)
    assert "user:***@host" in _redact_url(msg)
