"""Runtime settings from the environment or `.env`.

The Mistral API key is held as a SecretStr: it never appears in repr(),
logs or error messages. Use `settings.mistral_api_key.get_secret_value()`
only at the point where the HTTP header is built.
"""
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/andsoforth/settings.py -> repo root is three levels up.
REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mistral_api_key: SecretStr | None = None
    database_url: str = "postgresql+psycopg://andsoforth:andsoforth@localhost:5432/andsoforth"
    test_database_url: str = (
        "postgresql+psycopg://andsoforth:andsoforth@localhost:5432/andsoforth_test"
    )
    data_dir: Path = REPO_ROOT / "data"
    config_dir: Path = REPO_ROOT / "config"

    nginx_port: int = 8081
    tailscale_https_port: int = 8444
    feed_base_url: str = ""

    def resolved_data_dir(self) -> Path:
        """data_dir as an absolute path; relative paths count from the repo root."""
        return self.data_dir if self.data_dir.is_absolute() else REPO_ROOT / self.data_dir

    def resolved_config_dir(self) -> Path:
        return self.config_dir if self.config_dir.is_absolute() else REPO_ROOT / self.config_dir


@lru_cache
def get_settings() -> Settings:
    return Settings()
