"""Syllabus version repository."""
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.syllabus_version import SyllabusVersion
from app.repositories.base import BaseRepository


class SyllabusVersionRepository(BaseRepository[SyllabusVersion]):
    def __init__(self, db: Session):
        super().__init__(SyllabusVersion, db)

    def get_by_exam(
        self, exam_id, include_inactive: bool = True, skip: int = 0, limit: int = 100
    ) -> List[SyllabusVersion]:
        query = self.db.query(SyllabusVersion).filter(
            SyllabusVersion.exam_id == exam_id, SyllabusVersion.deleted_at.is_(None)
        )
        if not include_inactive:
            query = query.filter(SyllabusVersion.is_active.is_(True))
        return query.order_by(SyllabusVersion.created_at.desc()).offset(skip).limit(limit).all()

    def count_by_exam(self, exam_id, include_inactive: bool = True) -> int:
        query = self.db.query(SyllabusVersion).filter(
            SyllabusVersion.exam_id == exam_id, SyllabusVersion.deleted_at.is_(None)
        )
        if not include_inactive:
            query = query.filter(SyllabusVersion.is_active.is_(True))
        return query.count()

    def get_by_version(self, exam_id, version: str) -> Optional[SyllabusVersion]:
        return (
            self.db.query(SyllabusVersion)
            .filter(
                SyllabusVersion.exam_id == exam_id,
                SyllabusVersion.version == version,
                SyllabusVersion.deleted_at.is_(None),
            )
            .first()
        )

    def deactivate_siblings(self, exam_id, exclude_id: UUID) -> None:
        """Deactivate every other syllabus version of the exam."""
        query = self.db.query(SyllabusVersion).filter(
            SyllabusVersion.exam_id == exam_id,
            SyllabusVersion.id != exclude_id,
            SyllabusVersion.deleted_at.is_(None),
            SyllabusVersion.is_active.is_(True),
        )
        for syllabus in query.all():
            syllabus.is_active = False
            self.db.add(syllabus)
        self.db.commit()
