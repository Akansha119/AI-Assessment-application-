"""Exam pattern service.

Raises:
    LookupError — referenced exam (or pattern) not found.
    ValueError  — business-rule conflict (duplicate default, etc.).

The "single default per exam" rule is enforced twice: proactively here (clearing
the previous default) and reactively by a partial unique index in the database
(``uq_exam_patterns_default_per_exam``), so concurrent requests cannot create
two defaults.
"""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.exam_pattern import ExamPattern
from app.repositories.exam_pattern_repository import ExamPatternRepository
from app.repositories.exam_repository import ExamRepository
from app.schemas.exam_pattern import ExamPatternCreate, ExamPatternUpdate


class ExamPatternService:
    def __init__(self, db: Session):
        self.db = db
        self.patterns = ExamPatternRepository(db)
        self.exams = ExamRepository(db)

    def create(self, pattern_in: ExamPatternCreate) -> ExamPattern:
        if self.exams.get(pattern_in.exam_id) is None:
            raise LookupError("Exam not found")
        # Clear any existing default *before* inserting the new one, otherwise the
        # partial unique index would reject the insert.
        if pattern_in.is_default:
            self.patterns.clear_default(pattern_in.exam_id)
        pattern = ExamPattern(**pattern_in.model_dump())
        self.db.add(pattern)
        self.db.commit()
        self.db.refresh(pattern)
        return pattern

    def get(self, pattern_id) -> Optional[ExamPattern]:
        return self.patterns.get(pattern_id)

    def list_by_exam(self, exam_id, skip: int = 0, limit: int = 100) -> List[ExamPattern]:
        return self.patterns.get_by_exam(exam_id, skip=skip, limit=limit)

    def count_by_exam(self, exam_id) -> int:
        return self.patterns.count_by_exam(exam_id)

    def update(self, pattern_id, pattern_in: ExamPatternUpdate) -> Optional[ExamPattern]:
        pattern = self.patterns.get(pattern_id)
        if pattern is None:
            return None
        data = pattern_in.model_dump(exclude_unset=True)
        exam_id = pattern.exam_id
        if data.get("is_default") is True:
            self.patterns.clear_default(exam_id, exclude_id=pattern.id)
        for field, value in data.items():
            setattr(pattern, field, value)
        self.db.add(pattern)
        self.db.commit()
        self.db.refresh(pattern)
        return pattern

    def delete(self, pattern_id) -> bool:
        return self.patterns.soft_delete(pattern_id)
