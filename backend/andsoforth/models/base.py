"""Declarative base with a fixed naming convention.

Fixed constraint names keep Alembic migrations deterministic and make
`downgrade` work without guessing names Postgres generated.
"""
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def created_at_column() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


def check_in(column: str, values: type[StrEnum] | tuple[str, ...], name: str) -> CheckConstraint:
    """CHECK constraint `column IN (...)`; plain strings instead of PG enums keep migrations simple."""
    items = [v.value for v in values] if isinstance(values, type) else list(values)
    quoted = ", ".join(f"'{v}'" for v in items)
    return CheckConstraint(f"{column} IN ({quoted})", name=name)
