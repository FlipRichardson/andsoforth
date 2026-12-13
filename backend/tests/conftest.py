"""Shared test setup.

Tests never call real APIs and never see a real key: every test runs with
a fake MISTRAL_API_KEY, even if the developer's `.env` contains a real one
(environment variables take priority over `.env`).
"""
import pytest

from andsoforth.settings import get_settings

FAKE_KEY = "test-key-must-never-appear-in-output-0123456789"


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch, tmp_path):
    monkeypatch.setenv("MISTRAL_API_KEY", FAKE_KEY)
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
