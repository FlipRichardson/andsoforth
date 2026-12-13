from pathlib import Path

from andsoforth.settings import REPO_ROOT, Settings, get_settings

from .conftest import FAKE_KEY


def test_key_comes_from_environment_and_is_hidden():
    s = get_settings()
    assert s.mistral_api_key.get_secret_value() == FAKE_KEY
    assert FAKE_KEY not in repr(s)
    assert FAKE_KEY not in str(s.model_dump())


def test_relative_data_dir_counts_from_repo_root():
    s = Settings(data_dir=Path("data"))
    assert s.resolved_data_dir() == REPO_ROOT / "data"


def test_absolute_data_dir_is_kept(tmp_path):
    s = Settings(data_dir=tmp_path)
    assert s.resolved_data_dir() == tmp_path
