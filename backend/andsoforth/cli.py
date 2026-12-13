"""Command line: `python -m andsoforth <command>`.

Milestone 1 adds `run`, `resume` and `status` step by step. `doctor`
checks the local setup without spending money and never prints the key.
"""
import argparse
import re
import sys

from sqlalchemy import create_engine, text

from . import __version__
from .config import ConfigError, load_config
from .settings import get_settings


def _check_database(url: str) -> tuple[bool, str]:
    try:
        engine = create_engine(url, connect_args={"connect_timeout": 3})
        with engine.connect() as conn:
            version = conn.execute(text("SHOW server_version")).scalar_one()
        engine.dispose()
        return True, f"PostgreSQL {version}"
    except Exception as exc:  # noqa: BLE001 - doctor reports, it does not crash
        # Only the exception type and first line: connection errors can echo the URL.
        first_line = str(exc).splitlines()[0] if str(exc) else ""
        return False, f"{type(exc).__name__}: {_redact_url(first_line)}"


def _redact_url(message: str) -> str:
    """Hide passwords in URLs like scheme://user:password@host."""
    return re.sub(r"(://[^:/@\s]+:)[^@\s]+@", r"\1***@", message)


def cmd_doctor(_args: argparse.Namespace) -> int:
    s = get_settings()
    ok = True
    lines = [f"andsoforth {__version__}", f"python {sys.version.split()[0]}"]

    lines.append(f"MISTRAL_API_KEY: {'set' if s.mistral_api_key else 'NOT SET'}")

    data_dir = s.resolved_data_dir()
    lines.append(f"data dir: {data_dir} ({'exists' if data_dir.is_dir() else 'missing, created on first run'})")

    config_dir = s.resolved_config_dir()
    try:
        cfg = load_config(config_dir)
        lines.append(
            f"config: ok ({config_dir}; channels: {', '.join(cfg.channels)}; "
            f"profiles: {', '.join(cfg.profiles.profiles)})"
        )
    except ConfigError as exc:
        lines.append(f"config: FAILED\n{exc}")
        ok = False

    db_ok, db_msg = _check_database(s.database_url)
    lines.append(f"database: {'ok' if db_ok else 'FAILED'} ({db_msg})")
    ok = ok and db_ok

    print("\n".join(lines))
    return 0 if ok else 1


def cmd_migrate(_args: argparse.Namespace) -> int:
    from .db import upgrade

    upgrade()
    print("database is at the latest migration")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="andsoforth", description=__doc__.splitlines()[0])
    parser.add_argument("--version", action="version", version=f"andsoforth {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="check settings, folders and database")
    doctor.set_defaults(func=cmd_doctor)

    migrate = sub.add_parser("migrate", help="upgrade the database to the latest migration")
    migrate.set_defaults(func=cmd_migrate)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
