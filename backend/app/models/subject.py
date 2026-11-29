"""Subject model."""
import uuid
from typing import List, Optional

from sqlalchemy import Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


class Subject(Base, BaseModel):
    __tablename__ = "subjects"
    __table_args__ = (
        # Unique only among live rows so a soft-deleted subject code can be reused.
        Index(
            "ix_subjects_code",
            "code",
            unique=True,
            sqlite_where=text("deleted_at IS NULL"),
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    exam_mappings: Mapped[List["ExamSubject"]] = relationship(
        "ExamSubject", back_populates="subject", cascade="all, delete-orphan"
    )
    topics: Mapped[List["Topic"]] = relationship(
        "Topic", back_populates="subject", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Subject id={self.id} code={self.code}>"
