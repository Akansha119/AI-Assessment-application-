"""Examination model."""
import uuid
from typing import List, Optional

from sqlalchemy import Boolean, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


class Exam(Base, BaseModel):
    __tablename__ = "exams"
    __table_args__ = (
        # Unique only among live rows so a soft-deleted exam code can be reused.
        Index(
            "ix_exams_code",
            "code",
            unique=True,
            sqlite_where=text("deleted_at IS NULL"),
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    enrolled_users: Mapped[List["User"]] = relationship(
        "User", secondary="user_exams", back_populates="enrolled_exams"
    )
    subjects: Mapped[List["ExamSubject"]] = relationship(
        "ExamSubject", foreign_keys="ExamSubject.exam_id", cascade="all, delete-orphan"
    )
    patterns: Mapped[List["ExamPattern"]] = relationship(
        "ExamPattern", foreign_keys="ExamPattern.exam_id", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Exam id={self.id} code={self.code}>"
