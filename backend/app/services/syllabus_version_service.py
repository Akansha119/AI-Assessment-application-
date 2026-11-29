"""Syllabus version service.

Raises:
    LookupError — referenced exam not found.
    ValueError  — duplicate version label for the same exam.
"""
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.syllabus_version import SyllabusVersion
from app.repositories.exam_repository import ExamRepository
from app.repositories.syllabus_version_repository import SyllabusVersionRepository
from app.schemas.syllabus_version import SyllabusVersionCreate, SyllabusVersionUpdate


class SyllabusVersionService:
    def __init__(self, db: Session):
        self.db = db
        self.syllabi = SyllabusVersionRepository(db)
        self.exams = ExamRepository(db)

    def create(self, syllabus_in: SyllabusVersionCreate) -> SyllabusVersion:
        if self.exams.get(syllabus_in.exam_id) is None:
            raise LookupError("Exam not found")
        if self.syllabi.get_by_version(syllabus_in.exam_id, syllabus_in.version):
            raise ValueError("Syllabus version already exists for this exam")
        syllabus = SyllabusVersion(**syllabus_in.model_dump())
        self.db.add(syllabus)
        self.db.flush()
        if syllabus.is_active:
            self.syllabi.deactivate_siblings(syllabus.exam_id, exclude_id=syllabus.id)
        self.db.commit()
        self.db.refresh(syllabus)
        return syllabus

    def get(self, syllabus_id) -> Optional[SyllabusVersion]:
        return self.syllabi.get(syllabus_id)

    def list_by_exam(
        self, exam_id, include_inactive: bool = True, skip: int = 0, limit: int = 100
    ) -> List[SyllabusVersion]:
        return self.syllabi.get_by_exam(
            exam_id, include_inactive=include_inactive, skip=skip, limit=limit
        )

    def count_by_exam(self, exam_id, include_inactive: bool = True) -> int:
        return self.syllabi.count_by_exam(exam_id, include_inactive=include_inactive)

    def update(
        self, syllabus_id, syllabus_in: SyllabusVersionUpdate
    ) -> Optional[SyllabusVersion]:
        syllabus = self.syllabi.get(syllabus_id)
        if syllabus is None:
            return None
        data = syllabus_in.model_dump(exclude_unset=True)
        if "version" in data and data["version"] != syllabus.version:
            clash = self.syllabi.get_by_version(syllabus.exam_id, data["version"])
            if clash:
                raise ValueError("Syllabus version already exists for this exam")
        for field, value in data.items():
            setattr(syllabus, field, value)
        self.db.add(syllabus)
        self.db.flush()
        if syllabus.is_active:
            self.syllabi.deactivate_siblings(syllabus.exam_id, exclude_id=syllabus.id)
        self.db.commit()
        self.db.refresh(syllabus)
        return syllabus

    def activate(self, syllabus_id) -> Optional[SyllabusVersion]:
        syllabus = self.syllabi.get(syllabus_id)
        if syllabus is None:
            return None
        syllabus.is_active = True
        self.db.add(syllabus)
        self.db.flush()
        self.syllabi.deactivate_siblings(syllabus.exam_id, exclude_id=syllabus.id)
        self.db.commit()
        self.db.refresh(syllabus)
        return syllabus

    def delete(self, syllabus_id) -> bool:
        return self.syllabi.soft_delete(syllabus_id)
