"""Assessment models: tests, attempts, answers and results."""
import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


class Test(Base, BaseModel):
    __tablename__ = "tests"

    exam_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("exams.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    topic_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    test_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="custom_practice"
    )
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    marks_per_correct: Mapped[float] = mapped_column(
        Float, nullable=False, default=1.0
    )
    negative_marks: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    randomize_questions: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    randomize_options: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="draft", index=True
    )
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    questions: Mapped[List["TestQuestion"]] = relationship(
        "TestQuestion",
        back_populates="test",
        cascade="all, delete-orphan",
        order_by="TestQuestion.display_order",
    )
    attempts: Mapped[List["TestAttempt"]] = relationship(
        "TestAttempt", back_populates="test", cascade="all, delete-orphan"
    )


class TestQuestion(Base, BaseModel):
    __tablename__ = "test_questions"
    __table_args__ = (
        UniqueConstraint(
            "test_id", "question_version_id", name="uq_test_questions_version"
        ),
    )

    test_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("question_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    marks: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    test: Mapped["Test"] = relationship("Test", back_populates="questions")
    version = relationship("QuestionVersion")


class TestAttempt(Base, BaseModel):
    __tablename__ = "test_attempts"

    test_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="in_progress", index=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    time_limit_enforced: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    question_order: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    option_orders: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    last_saved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    test: Mapped["Test"] = relationship("Test", back_populates="attempts")
    answers: Mapped[List["StudentAnswer"]] = relationship(
        "StudentAnswer",
        back_populates="attempt",
        cascade="all, delete-orphan",
        order_by="StudentAnswer.created_at",
    )
    result: Mapped[Optional["TestResult"]] = relationship(
        "TestResult",
        back_populates="attempt",
        cascade="all, delete-orphan",
        uselist=False,
    )


class StudentAnswer(Base, BaseModel):
    __tablename__ = "student_answers"
    __table_args__ = (
        UniqueConstraint(
            "attempt_id", "question_version_id", name="uq_student_answers_question"
        ),
    )

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("test_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("question_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    selected_option_ids: Mapped[str] = mapped_column(
        Text, nullable=False, default="[]"
    )
    is_marked_for_review: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    answered_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    time_spent_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )

    attempt: Mapped["TestAttempt"] = relationship(
        "TestAttempt", back_populates="answers"
    )
    version = relationship("QuestionVersion")


class TestResult(Base, BaseModel):
    __tablename__ = "test_results"
    __table_args__ = (
        UniqueConstraint("attempt_id", name="uq_test_results_attempt"),
    )

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("test_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    total_marks: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    marks_obtained: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    incorrect_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unanswered_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_response_time_seconds: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0
    )
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    attempt: Mapped["TestAttempt"] = relationship(
        "TestAttempt", back_populates="result"
    )
