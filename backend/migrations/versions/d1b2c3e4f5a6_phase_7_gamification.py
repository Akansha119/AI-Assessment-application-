"""phase 7 gamification

Revision ID: d1b2c3e4f5a6
Revises: c9a1d2e3f4b5
Create Date: 2026-12-03 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d1b2c3e4f5a6"
down_revision: Union[str, None] = "c9a1d2e3f4b5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _timestamps():
    return [
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=True,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    ]


def upgrade() -> None:
    op.create_table(
        "badges",
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("icon", sa.String(length=50), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("criteria_type", sa.String(length=40), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=False),
        sa.Column("min_tests", sa.Integer(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index(op.f("ix_badges_code"), "badges", ["code"], unique=False)
    op.create_index(
        op.f("ix_badges_category"), "badges", ["category"], unique=False
    )

    op.create_table(
        "badge_awards",
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("badge_id", sa.Uuid(), nullable=False),
        sa.Column("awarded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_type", sa.String(length=30), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["badge_id"], ["badges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "student_id", "badge_id", name="uq_badge_awards_student_badge"
        ),
    )
    op.create_index(
        op.f("ix_badge_awards_student_id"),
        "badge_awards",
        ["student_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_badge_awards_badge_id"),
        "badge_awards",
        ["badge_id"],
        unique=False,
    )

    op.create_table(
        "streaks",
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("current_streak", sa.Integer(), nullable=False),
        sa.Column("longest_streak", sa.Integer(), nullable=False),
        sa.Column("total_practice_days", sa.Integer(), nullable=False),
        sa.Column("last_practice_date", sa.Date(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("student_id", name="uq_streaks_student"),
    )
    op.create_index(
        op.f("ix_streaks_student_id"), "streaks", ["student_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_streaks_student_id"), table_name="streaks")
    op.drop_table("streaks")
    op.drop_index(op.f("ix_badge_awards_badge_id"), table_name="badge_awards")
    op.drop_index(op.f("ix_badge_awards_student_id"), table_name="badge_awards")
    op.drop_table("badge_awards")
    op.drop_index(op.f("ix_badges_category"), table_name="badges")
    op.drop_index(op.f("ix_badges_code"), table_name="badges")
    op.drop_table("badges")
