"""Shared test setup.

Tests never call real APIs and never see a real key: every test runs with
a fake MISTRAL_API_KEY, even if the developer's `.env` contains a real one
(environment variables take priority over `.env`).

Database tests run against PostgreSQL (TEST_DATABASE_URL, a separate
`*_test` database), never SQLite. Start it with `wsl docker compose up -d db`.
"""
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from andsoforth.settings import Settings, get_settings

FAKE_KEY = "test-key-must-never-appear-in-output-0123456789"


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch, tmp_path):
    monkeypatch.setenv("MISTRAL_API_KEY", FAKE_KEY)
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _test_db_url() -> str:
    url = Settings().test_database_url
    name = make_url(url).database or ""
    if not name.endswith("_test"):
        pytest.exit(f"TEST_DATABASE_URL must point to a *_test database, got {name!r}", returncode=2)
    return url


def reset_schema(engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))


@pytest.fixture(scope="session")
def db_url() -> str:
    url = _test_db_url()
    engine = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect():
            pass
    except Exception as exc:  # noqa: BLE001
        pytest.exit(
            f"Test database not reachable ({type(exc).__name__}). "
            "Start it with: wsl docker compose up -d db",
            returncode=2,
        )
    finally:
        engine.dispose()
    return url


@pytest.fixture(scope="session")
def migrated_engine(db_url):
    """The test database, wiped and migrated to head once per session."""
    from andsoforth.db import upgrade

    engine = create_engine(db_url)
    reset_schema(engine)
    upgrade(db_url)
    yield engine
    engine.dispose()


@pytest.fixture
def committed_db(migrated_engine, db_url, monkeypatch):
    """For code that commits itself (runner, CLI): the app's DATABASE_URL points
    to the test database, and all tables are emptied before and after."""
    from andsoforth.db import get_engine

    def truncate():
        with migrated_engine.begin() as conn:
            conn.execute(text("TRUNCATE channels, episodes, sources, jobs RESTART IDENTITY CASCADE"))

    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    get_engine.cache_clear()
    truncate()
    yield migrated_engine
    truncate()
    get_engine.cache_clear()


@pytest.fixture
def db_session(migrated_engine):
    """A session whose work is rolled back after the test."""
    conn = migrated_engine.connect()
    outer = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        conn.close()
