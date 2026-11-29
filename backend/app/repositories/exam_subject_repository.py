"""Exam-subject mapping repository."""
from typing import List, Optional

from sqlalchemy.orm import Session, selectinload

from app.models.exam_subject import ExamSubject
from app.repositories.base import BaseRepository


class ExamSubjectRepository(BaseRepository[ExamSubject]):
    def __init__(self, db: Session):
        super().__init__(ExamSubject, db)

    def get_multi(self, skip: int = 0, limit: int = 200) -> List[ExamSubject]:
        return (
            self.db.query(ExamSubject)
            .options(selectinload(ExamSubject.subject))
            .filter(ExamSubject.deleted_at.is_(None))
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_exam(self, exam_id, skip: int = 0, limit: int = 200) -> List[ExamSubject]:
        return (
            self.db.query(ExamSubject)
            .options(selectinload(ExamSubject.subject))
            .filter(ExamSubject.exam_id == exam_id, ExamSubject.deleted_at.is_(None))
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_by_exam(self, exam_id) -> int:
        return (
            self.db.query(ExamSubject)
            .filter(ExamSubject.exam_id == exam_id, ExamSubject.deleted_at.is_(None))
            .count()
        )

    def get_pair(self, exam_id, subject_id) -> Optional[ExamSubject]:
        return (
            self.db.query(ExamSubject)
            .filter(
                ExamSubject.exam_id == exam_id,
                ExamSubject.subject_id == subject_id,
                ExamSubject.deleted_at.is_(None),
            )
            .first()
        )
