"""Exam pattern repository."""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.exam_pattern import ExamPattern
from app.repositories.base import BaseRepository


class ExamPatternRepository(BaseRepository[ExamPattern]):
    def __init__(self, db: Session):
        super().__init__(ExamPattern, db)

    def get_by_exam(self, exam_id, skip: int = 0, limit: int = 100) -> List[ExamPattern]:
        return (
            self.db.query(ExamPattern)
            .filter(ExamPattern.exam_id == exam_id, ExamPattern.deleted_at.is_(None))
            .order_by(ExamPattern.created_at)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_by_exam(self, exam_id) -> int:
        return (
            self.db.query(ExamPattern)
            .filter(ExamPattern.exam_id == exam_id, ExamPattern.deleted_at.is_(None))
            .count()
        )

    def clear_default(self, exam_id, exclude_id=None) -> None:
        """Clear is_default on all patterns of an exam (optionally sparing one)."""
        query = self.db.query(ExamPattern).filter(
            ExamPattern.exam_id == exam_id,
            ExamPattern.is_default.is_(True),
            ExamPattern.deleted_at.is_(None),
        )
        if exclude_id is not None:
            query = query.filter(ExamPattern.id != exclude_id)
        for pattern in query.all():
            pattern.is_default = False
            self.db.add(pattern)
        self.db.commit()
