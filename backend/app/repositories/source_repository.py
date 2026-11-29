"""Source repository queries."""
from typing import Optional

from sqlalchemy.orm import Session

from app.models.source import Source, SourceChunk, SourceDocument, SourceVersion
from app.repositories.base import BaseRepository


class SourceRepository(BaseRepository[Source]):
    def __init__(self, db: Session):
        super().__init__(Source, db)

    def list_sources(self, skip: int = 0, limit: int = 100):
        return (
            self.db.query(Source)
            .filter(Source.deleted_at.is_(None))
            .order_by(Source.title)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_sources(self) -> int:
        return self.db.query(Source).filter(Source.deleted_at.is_(None)).count()

    def get_by_title(self, title: str) -> Optional[Source]:
        return (
            self.db.query(Source)
            .filter(Source.title == title, Source.deleted_at.is_(None))
            .first()
        )


class SourceVersionRepository(BaseRepository[SourceVersion]):
    def __init__(self, db: Session):
        super().__init__(SourceVersion, db)

    def get_by_source(self, source_id, skip: int = 0, limit: int = 100):
        return (
            self.db.query(SourceVersion)
            .filter(
                SourceVersion.source_id == source_id,
                SourceVersion.deleted_at.is_(None),
            )
            .order_by(SourceVersion.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_by_source(self, source_id) -> int:
        return (
            self.db.query(SourceVersion)
            .filter(
                SourceVersion.source_id == source_id,
                SourceVersion.deleted_at.is_(None),
            )
            .count()
        )

    def get_latest_active(self, source_id):
        return (
            self.db.query(SourceVersion)
            .filter(
                SourceVersion.source_id == source_id,
                SourceVersion.is_active.is_(True),
                SourceVersion.deleted_at.is_(None),
            )
            .order_by(SourceVersion.created_at.desc())
            .first()
        )


class SourceDocumentRepository(BaseRepository[SourceDocument]):
    def __init__(self, db: Session):
        super().__init__(SourceDocument, db)

    def get_by_checksum(self, checksum: str):
        return (
            self.db.query(SourceDocument)
            .filter(
                SourceDocument.checksum == checksum,
                SourceDocument.deleted_at.is_(None),
            )
            .first()
        )


class SourceChunkRepository(BaseRepository[SourceChunk]):
    def __init__(self, db: Session):
        super().__init__(SourceChunk, db)

    def list_by_source(self, source_id, skip: int = 0, limit: int = 100):
        return (
            self.db.query(SourceChunk)
            .filter(
                SourceChunk.source_id == source_id,
                SourceChunk.deleted_at.is_(None),
            )
            .order_by(SourceChunk.created_at, SourceChunk.chunk_index)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_by_source(self, source_id) -> int:
        return (
            self.db.query(SourceChunk)
            .filter(
                SourceChunk.source_id == source_id,
                SourceChunk.deleted_at.is_(None),
            )
            .count()
        )

    def get_many(self, ids):
        if not ids:
            return []
        return (
            self.db.query(SourceChunk)
            .filter(SourceChunk.id.in_(ids), SourceChunk.deleted_at.is_(None))
            .all()
        )
