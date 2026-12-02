"""Enforce a single live default pattern per exam.

The service already clears the previous default, but concurrent requests could
race past that check. A partial unique index makes the rule authoritative in the
database: at most one row per ``exam_id`` may have ``is_default`` set among live
(non-deleted) rows.

Existing duplicate defaults (if any) are resolved first, keeping the most
recently created default per exam.

Revision ID: 8c1d5b7e2f90
Revises: 4f2a9c7d1b6e
Create Date: 2026-11-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8c1d5b7e2f90"
down_revision: Union[str, None] = "4f2a9c7d1b6e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEX_NAME = "uq_exam_patterns_default_per_exam"
DEFAULT_PREDICATE = sa.text("is_default AND deleted_at IS NULL")

DEDUPLICATE_DEFAULTS = sa.text(
    """
    UPDATE exam_patterns
    SET is_default = FALSE
    WHERE is_default
      AND deleted_at IS NULL
      AND id NOT IN (
          SELECT id FROM (
              SELECT id,
                     ROW_NUMBER() OVER (
                         PARTITION BY exam_id
                         ORDER BY created_at DESC, id DESC
                     ) AS row_num
              FROM exam_patterns
              WHERE is_default AND deleted_at IS NULL
          ) ranked
          WHERE row_num = 1
      )
    """
)


def upgrade() -> None:
    op.execute(DEDUPLICATE_DEFAULTS)
    op.create_index(
        INDEX_NAME,
        "exam_patterns",
        ["exam_id"],
        unique=True,
        sqlite_where=DEFAULT_PREDICATE,
        postgresql_where=DEFAULT_PREDICATE,
    )


def downgrade() -> None:
    op.drop_index(INDEX_NAME, table_name="exam_patterns")
