"""Soft-delete aware unique indexes.

The original schema used plain unique indexes on users.email, roles.name,
exams.code and subjects.code. Because soft deletion only sets ``deleted_at``,
those indexes also covered deleted rows, so re-using a value after deleting the
original record failed with an IntegrityError (HTTP 500).

These indexes become partial (``WHERE deleted_at IS NULL``), which is supported
by both PostgreSQL and SQLite (>= 3.8).

Revision ID: 4f2a9c7d1b6e
Revises: 100d7c8da84a
Create Date: 2026-11-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4f2a9c7d1b6e"
down_revision: Union[str, None] = "100d7c8da84a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEXES = (
    ("ix_users_email", "users", "email"),
    ("ix_roles_name", "roles", "name"),
    ("ix_exams_code", "exams", "code"),
    ("ix_subjects_code", "subjects", "code"),
)

LIVE = sa.text("deleted_at IS NULL")


def upgrade() -> None:
    for index_name, table_name, column_name in INDEXES:
        op.drop_index(index_name, table_name=table_name)
        op.create_index(
            index_name,
            table_name,
            [column_name],
            unique=True,
            sqlite_where=LIVE,
            postgresql_where=LIVE,
        )


def downgrade() -> None:
    for index_name, table_name, column_name in INDEXES:
        op.drop_index(index_name, table_name=table_name)
        op.create_index(index_name, table_name, [column_name], unique=True)
