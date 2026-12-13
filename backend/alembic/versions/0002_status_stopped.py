"""episode status 'stopped' (run halted on request with --to-step)

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-13
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD = "status IN ('new', 'running', 'failed', 'finished', 'published')"
NEW = "status IN ('new', 'running', 'stopped', 'failed', 'finished', 'published')"


def upgrade() -> None:
    op.drop_constraint(op.f("ck_episodes_status"), "episodes", type_="check")
    op.create_check_constraint(op.f("ck_episodes_status"), "episodes", NEW)


def downgrade() -> None:
    op.execute("UPDATE episodes SET status = 'failed' WHERE status = 'stopped'")
    op.drop_constraint(op.f("ck_episodes_status"), "episodes", type_="check")
    op.create_check_constraint(op.f("ck_episodes_status"), "episodes", OLD)
