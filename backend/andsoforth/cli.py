"""Command line: `python -m andsoforth <command>`.

    run <pdf> [--channel ml] [--profile standard] [--note ...]
    resume <id> [--from-step N] [--to-step N]
    status [<id>]
    doctor     checks the setup without spending money; never prints the key
    migrate    upgrades the database
"""
import argparse
import re
import sys
from pathlib import Path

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


# --- pipeline commands -------------------------------------------------------
# Factories are module-level so tests can replace them (fake client, test steps).

def make_client():
    from .llm import client_from_settings

    return client_from_settings()


def make_steps():
    from .pipeline.steps import default_steps

    return default_steps()


def _run(episode_id: str, from_step: int | None, to_step: int,
         max_segments: int | None = None) -> int:
    from .config import get_config
    from .db import get_engine
    from .llm import MistralError
    from .pipeline.runner import EpisodeBusyError, run_episode

    try:
        client = make_client()
    except MistralError as exc:
        print(f"error: {exc}")
        return 2
    try:
        run_episode(
            episode_id, steps=make_steps(), data_dir=get_settings().resolved_data_dir(),
            config=get_config(), client=client, engine=get_engine(),
            from_step=from_step, to_step=to_step, max_segments=max_segments,
        )
    except EpisodeBusyError as exc:
        print(f"error: {exc}")
        return 3
    except KeyboardInterrupt:
        _write_review(episode_id)
        print(f"\ninterrupted. Continue with: python -m andsoforth resume {episode_id}")
        return 130
    except Exception as exc:  # noqa: BLE001 - recorded in the DB and error.log by the runner
        _write_review(episode_id)
        print(f"failed: {type(exc).__name__}: {exc}")
        print(f"details in data/episodes/{episode_id}/error.log")
        print(f"continue with: python -m andsoforth resume {episode_id}")
        return 1
    _write_review(episode_id)
    print(f"episode {episode_id}: done through step {to_step}")
    return 0


def _write_review(episode_id: str) -> None:
    """review.md from whatever exists; a broken review never fails a run."""
    from .pipeline.review import write_review
    from .pipeline.workspace import Workspace

    ws = Workspace(get_settings().resolved_data_dir(), episode_id)
    if not ws.settings_file.exists():
        return
    try:
        write_review(ws)
        print(f"review: {ws.review}")
    except Exception as exc:  # noqa: BLE001
        print(f"warning: review.md could not be written ({type(exc).__name__}: {exc})")


def cmd_review(args: argparse.Namespace) -> int:
    _write_review(args.episode_id)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    from .config import get_config
    from .db import get_engine
    from .episodes import EpisodeInputError, create_episode

    if not get_settings().mistral_api_key:
        print("error: MISTRAL_API_KEY is not set (environment or .env)")
        return 2
    try:
        episode_id = create_episode(
            args.pdf, config=get_config(), engine=get_engine(),
            data_dir=get_settings().resolved_data_dir(), channel=args.channel, profile=args.profile,
            note=args.note, note_file=args.note_file, listener=args.listener, banter=args.banter,
            cold_open=False if args.no_cold_open else None, minutes=args.minutes,
        )
    except (EpisodeInputError, OSError) as exc:
        print(f"error: {exc}")
        return 2
    print(f"episode {episode_id}")
    return _run(episode_id, from_step=None, to_step=args.to_step,
                max_segments=args.max_segments)


def cmd_resume(args: argparse.Namespace) -> int:
    return _run(args.episode_id, from_step=args.from_step, to_step=args.to_step,
                max_segments=args.max_segments)


def cmd_status(args: argparse.Namespace) -> int:
    from sqlalchemy import select

    from .db import get_engine, session_scope
    from .llm import LlmLog
    from .models import Episode
    from .pipeline.runner import load_settings
    from .pipeline.workspace import Workspace

    with session_scope(get_engine()) as s:
        if not args.episode_id:
            rows = s.scalars(select(Episode).order_by(Episode.created_at.desc()).limit(args.limit)).all()
            if not rows:
                print("no episodes yet")
                return 0
            print(f"{'id':<40} {'status':<9} {'step':>4}  title")
            for ep in rows:
                step = "-" if ep.current_step is None else str(ep.current_step)
                print(f"{ep.id:<40} {ep.status:<9} {step:>4}  {ep.title or ''}")
            return 0

        ep = s.get(Episode, args.episode_id)
        if ep is None:
            print(f"episode {args.episode_id!r} not found")
            return 1
        ws = Workspace(get_settings().resolved_data_dir(), ep.id)
        lines = [
            f"episode:   {ep.id}",
            f"title:     {ep.title or '(not known yet)'}",
            f"status:    {ep.status} (step {ep.current_step if ep.current_step is not None else '-'})",
            f"profile:   {ep.profile}, cast {ep.cast}, banter {ep.banter}, cold open {'on' if ep.cold_open else 'off'}",
            f"sign-off:  {ep.signoff_by or '-'}",
            f"folder:    {ws.root}",
        ]
        if ep.director_note:
            lines.append(f"note:      {ep.director_note}")
        if ep.error:
            lines.append(f"error:     {ep.error}")
        if ws.settings_file.exists():
            settings = load_settings(ws)
            for step in make_steps():
                mark = "done" if step.is_done(ws, settings) else "-"
                lines.append(f"  step {step.number} {step.name:<10} {mark}")
        if ws.settings_file.exists():
            pages = _ocr_pages(ws, load_settings(ws).source_numbers)
            if pages:
                lines.append(f"ocr:       {pages} pages")
        if ws.llm_log_dir.exists():
            log = LlmLog(ws.llm_log_dir)
            if (totals := log.totals()).calls:
                lines.append(f"llm:       {totals.line()}")
                for step, t in log.by_step().items():
                    lines.append(f"  {step:<10} {t.line()}")
        print("\n".join(lines))
    return 0


def _ocr_pages(ws, source_numbers: list[int]) -> int:
    """Pages billed by Mistral OCR, from the saved raw responses (milestone 1.12 reports them)."""
    from .pipeline.workspace import read_json

    total = 0
    for n in source_numbers:
        path = ws.ocr_raw(n)
        if path.exists():
            usage = (read_json(path) or {}).get("usage_info") or {}
            total += usage.get("pages_processed", 0)
    return total


def _step(value: str) -> int:
    n = int(value)
    if not 0 <= n <= 5:
        raise argparse.ArgumentTypeError("steps 0 to 5 exist in milestone 1")
    return n


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="andsoforth", description=__doc__.splitlines()[0])
    parser.add_argument("--version", action="version", version=f"andsoforth {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="check settings, folders and database")
    doctor.set_defaults(func=cmd_doctor)

    migrate = sub.add_parser("migrate", help="upgrade the database to the latest migration")
    migrate.set_defaults(func=cmd_migrate)

    run = sub.add_parser("run", help="create an episode from a PDF and run the pipeline")
    run.add_argument("pdf", help="path to the PDF")
    run.add_argument("--channel", help="channel slug (default: the only channel)")
    run.add_argument("--profile", help="episode profile (default: the channel's)")
    run.add_argument("--note", help="director's note, e.g. 'focus on the method'")
    run.add_argument("--note-file", type=Path, help="director's note from a text file")
    run.add_argument("--listener", choices=["curious", "practitioner", "expert"])
    run.add_argument("--banter", choices=["off", "light", "playful"])
    run.add_argument("--no-cold-open", action="store_true")
    run.add_argument("--minutes", type=int, help="target length instead of the profile's")
    run.add_argument("--to-step", type=_step, default=5, help="stop after this step (default 5)")
    run.add_argument("--max-segments", type=int, metavar="N",
        help="write only the first N segments of step 3 (stops at step 3; for prompt iteration)")
    run.set_defaults(func=cmd_run)

    resume = sub.add_parser("resume", help="continue an episode; done steps are skipped")
    resume.add_argument("episode_id")
    resume.add_argument("--from-step", type=_step, help="delete this step's outputs and later ones, then rerun")
    resume.add_argument("--to-step", type=_step, default=5)
    resume.add_argument("--max-segments", type=int, metavar="N",
        help="write only the first N segments of step 3 (stops at step 3; for prompt iteration)")
    resume.set_defaults(func=cmd_resume)

    review = sub.add_parser("review", help="write review.md for an episode from its current outputs")
    review.add_argument("episode_id")
    review.set_defaults(func=cmd_review)

    status = sub.add_parser("status", help="list episodes, or show one in detail")
    status.add_argument("episode_id", nargs="?")
    status.add_argument("--limit", type=int, default=20)
    status.set_defaults(func=cmd_status)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
