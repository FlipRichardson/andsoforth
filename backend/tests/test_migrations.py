"""Alembic: up and down work, and the models match the migrations."""
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from andsoforth.db import downgrade, upgrade
from andsoforth.models import Base

from .conftest import reset_schema

TABLES = {"channels", "episodes", "sources", "jobs"}


def test_upgrade_downgrade_upgrade(db_url):
    engine = create_engine(db_url)
    try:
        reset_schema(engine)
        upgrade(db_url)
        assert TABLES <= set(inspect(engine).get_table_names())

        downgrade(db_url, "base")
        assert set(inspect(engine).get_table_names()) <= {"alembic_version"}

        upgrade(db_url)
        assert TABLES <= set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_models_match_migrations(migrated_engine):
    with migrated_engine.connect() as conn:
        ctx = MigrationContext.configure(
            conn, opts={"compare_type": True, "compare_server_default": True}
        )
        diff = compare_metadata(ctx, Base.metadata)
    assert diff == [], f"models and migrations differ, add a migration: {diff}"
