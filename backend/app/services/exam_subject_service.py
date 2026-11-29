"""Exam-subject mapping service.

Raises:
    LookupError — referenced exam or subject not found.
    ValueError  — duplicate mapping for the same exam/subject pair.
"""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.exam_subject import ExamSubject
from app.repositories.exam_repository import ExamRepository
from app.repositories.exam_subject_repository import ExamSubjectRepository
from app.repositories.subject_repository import SubjectRepository
from app.schemas.exam_subject import ExamSubjectCreate, ExamSubjectUpdate


class ExamSubjectService:
    def __init__(self, db: Session):
        self.db = db
        self.mappings = ExamSubjectRepository(db)
        self.exams = ExamRepository(db)
        self.subjects = SubjectRepository(db)

    def create(self, mapping_in: ExamSubjectCreate) -> ExamSubject:
        if self.exams.get(mapping_in.exam_id) is None:
            raise LookupError("Exam not found")
        if self.subjects.get(mapping_in.subject_id) is None:
            raise LookupError("Subject not found")
        if self.mappings.get_pair(mapping_in.exam_id, mapping_in.subject_id):
            raise ValueError("Subject is already mapped to this exam")
        mapping = ExamSubject(**mapping_in.model_dump())
        self.db.add(mapping)
        self.db.commit()
        self.db.refresh(mapping)
        return mapping

    def get(self, mapping_id) -> Optional[ExamSubject]:
        return self.mappings.get(mapping_id)

    def list_by_exam(self, exam_id, skip: int = 0, limit: int = 100) -> List[ExamSubject]:
        return self.mappings.get_by_exam(exam_id, skip=skip, limit=limit)

    def count_by_exam(self, exam_id) -> int:
        return self.mappings.count_by_exam(exam_id)

    def update(self, mapping_id, mapping_in: ExamSubjectUpdate) -> Optional[ExamSubject]:
        mapping = self.mappings.get(mapping_id)
        if mapping is None:
            return None
        data = mapping_in.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(mapping, field, value)
        self.db.add(mapping)
        self.db.commit()
        self.db.refresh(mapping)
        return mapping

    def delete(self, mapping_id) -> bool:
        return self.mappings.soft_delete(mapping_id)
