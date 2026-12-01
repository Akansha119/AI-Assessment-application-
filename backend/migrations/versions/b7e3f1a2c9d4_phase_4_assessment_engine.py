"""phase 4 assessment engine

Revision ID: b7e3f1a2c9d4
Revises: 61d7028e09b3
Create Date: 2026-11-29 22:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7e3f1a2c9d4"
down_revision: Union[str, None] = "61d7028e09b3"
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
        "tests",
        sa.Column("exam_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=True),
        sa.Column("topic_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("test_type", sa.String(length=30), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("marks_per_correct", sa.Float(), nullable=False),
        sa.Column("negative_marks", sa.Float(), nullable=False),
        sa.Column("randomize_questions", sa.Boolean(), nullable=False),
        sa.Column("randomize_options", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["exam_id"], ["exams.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_tests_exam_id"), "tests", ["exam_id"], unique=False)
    op.create_index(
        op.f("ix_tests_subject_id"), "tests", ["subject_id"], unique=False
    )
    op.create_index(op.f("ix_tests_topic_id"), "tests", ["topic_id"], unique=False)
    op.create_index(op.f("ix_tests_status"), "tests", ["status"], unique=False)

    op.create_table(
        "test_questions",
        sa.Column("test_id", sa.Uuid(), nullable=False),
        sa.Column("question_version_id", sa.Uuid(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("marks", sa.Float(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["test_id"], ["tests.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["question_version_id"], ["question_versions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "test_id", "question_version_id", name="uq_test_questions_version"
        ),
    )
    op.create_index(
        op.f("ix_test_questions_test_id"), "test_questions", ["test_id"], unique=False
    )
    op.create_index(
        op.f("ix_test_questions_question_version_id"),
        "test_questions",
        ["question_version_id"],
        unique=False,
    )

    op.create_table(
        "test_attempts",
        sa.Column("test_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("time_limit_enforced", sa.Boolean(), nullable=False),
        sa.Column("question_order", sa.Text(), nullable=False),
        sa.Column("option_orders", sa.Text(), nullable=False),
        sa.Column("last_saved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["test_id"], ["tests.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_test_attempts_test_id"), "test_attempts", ["test_id"], unique=False
    )
    op.create_index(
        op.f("ix_test_attempts_student_id"),
        "test_attempts",
        ["student_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_test_attempts_status"), "test_attempts", ["status"], unique=False
    )

    op.create_table(
        "student_answers",
        sa.Column("attempt_id", sa.Uuid(), nullable=False),
        sa.Column("question_version_id", sa.Uuid(), nullable=False),
        sa.Column("selected_option_ids", sa.Text(), nullable=False),
        sa.Column("is_marked_for_review", sa.Boolean(), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("time_spent_seconds", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["attempt_id"], ["test_attempts.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["question_version_id"], ["question_versions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "attempt_id", "question_version_id", name="uq_student_answers_question"
        ),
    )
    op.create_index(
        op.f("ix_student_answers_attempt_id"),
        "student_answers",
        ["attempt_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_student_answers_question_version_id"),
        "student_answers",
        ["question_version_id"],
        unique=False,
    )

    op.create_table(
        "test_results",
        sa.Column("attempt_id", sa.Uuid(), nullable=False),
        sa.Column("total_marks", sa.Float(), nullable=False),
        sa.Column("marks_obtained", sa.Float(), nullable=False),
        sa.Column("accuracy", sa.Float(), nullable=False),
        sa.Column("correct_count", sa.Integer(), nullable=False),
        sa.Column("incorrect_count", sa.Integer(), nullable=False),
        sa.Column("unanswered_count", sa.Integer(), nullable=False),
        sa.Column("avg_response_time_seconds", sa.Float(), nullable=False),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["attempt_id"], ["test_attempts.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", name="uq_test_results_attempt"),
    )
    op.create_index(
        op.f("ix_test_results_attempt_id"),
        "test_results",
        ["attempt_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_test_results_attempt_id"), table_name="test_results")
    op.drop_table("test_results")
    op.drop_index(
        op.f("ix_student_answers_question_version_id"), table_name="student_answers"
    )
    op.drop_index(
        op.f("ix_student_answers_attempt_id"), table_name="student_answers"
    )
    op.drop_table("student_answers")
    op.drop_index(op.f("ix_test_attempts_status"), table_name="test_attempts")
    op.drop_index(op.f("ix_test_attempts_student_id"), table_name="test_attempts")
    op.drop_index(op.f("ix_test_attempts_test_id"), table_name="test_attempts")
    op.drop_table("test_attempts")
    op.drop_index(
        op.f("ix_test_questions_question_version_id"), table_name="test_questions"
    )
    op.drop_index(op.f("ix_test_questions_test_id"), table_name="test_questions")
    op.drop_table("test_questions")
    op.drop_index(op.f("ix_tests_status"), table_name="tests")
    op.drop_index(op.f("ix_tests_topic_id"), table_name="tests")
    op.drop_index(op.f("ix_tests_subject_id"), table_name="tests")
    op.drop_index(op.f("ix_tests_exam_id"), table_name="tests")
    op.drop_table("tests")
