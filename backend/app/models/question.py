"""Question bank models (questions, versions, options, provenance, reviews)."""
import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


class Question(Base, BaseModel):
    __tablename__ = "questions"

    exam_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("exams.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    category: Mapped[str] = mapped_column(
        String(30), nullable=False, default="historical"
    )
    question_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="mcq_single"
    )
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="draft", index=True
    )
    # Maintained by the service; intentionally not a FK to avoid a table cycle.
    current_version_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        nullable=True, index=True
    )
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    versions: Mapped[List["QuestionVersion"]] = relationship(
        "QuestionVersion",
        back_populates="question",
        cascade="all, delete-orphan",
        foreign_keys="QuestionVersion.question_id",
    )
    current_version: Mapped[Optional["QuestionVersion"]] = relationship(
        "QuestionVersion",
        primaryjoin="foreign(Question.current_version_id) == QuestionVersion.id",
        viewonly=True,
        uselist=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Question id={self.id} status={self.status}>"


class QuestionVersion(Base, BaseModel):
    __tablename__ = "question_versions"
    __table_args__ = (
        UniqueConstraint(
            "question_id", "version_number", name="uq_question_versions_number"
        ),
    )

    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    correct_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(
        String(20), nullable=False, default="medium"
    )
    approval_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="draft", index=True
    )
    reviewer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    question = relationship("Question", back_populates="versions")
    options: Mapped[List["QuestionOption"]] = relationship(
        "QuestionOption",
        back_populates="version",
        cascade="all, delete-orphan",
        order_by="QuestionOption.display_order",
    )
    sources: Mapped[List["QuestionSource"]] = relationship(
        "QuestionSource", back_populates="version", cascade="all, delete-orphan"
    )
    reviews: Mapped[List["QuestionReview"]] = relationship(
        "QuestionReview",
        back_populates="version",
        cascade="all, delete-orphan",
        order_by="QuestionReview.created_at",
    )


class QuestionOption(Base, BaseModel):
    __tablename__ = "question_options"
    __table_args__ = (
        UniqueConstraint("version_id", "option_id", name="uq_question_options_label"),
    )

    version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("question_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    option_id: Mapped[str] = mapped_column(String(10), nullable=False)
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    version = relationship("QuestionVersion", back_populates="options")


class QuestionSource(Base, BaseModel):
    __tablename__ = "question_sources"

    version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("question_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_chunk_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("source_chunks.id", ondelete="SET NULL"), nullable=True
    )
    page_section: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    excerpt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retrieval_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    version = relationship("QuestionVersion", back_populates="sources")


class QuestionReview(Base, BaseModel):
    __tablename__ = "question_reviews"

    version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("question_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reviewer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decision: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending", index=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    version = relationship("QuestionVersion", back_populates="reviews")


class QuestionEmbedding(Base, BaseModel):
    __tablename__ = "question_embeddings"
    __table_args__ = (
        UniqueConstraint("version_id", name="uq_question_embeddings_version"),
    )

    version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("question_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    embedding: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
