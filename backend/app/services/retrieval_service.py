"""Deterministic RAG retrieval over indexed source chunks."""
from dataclasses import dataclass
from typing import Iterable, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.source import Source, SourceChunk
from app.services.embedding_service import embedding_service

MAX_CHUNKS_SCANNED = 5000


@dataclass
class RetrievalHit:
    chunk: SourceChunk
    source: Source
    score: float


class RetrievalService:
    def __init__(self, db: Session):
        self.db = db

    def search(
        self,
        query: str,
        *,
        limit: int = 6,
        source_ids: Optional[Iterable[UUID]] = None,
        min_score: float = 0.05,
    ) -> List[RetrievalHit]:
        if not (query or "").strip():
            return []
        source_id_list = list(source_ids) if source_ids else []
        db_query = (
            self.db.query(SourceChunk, Source)
            .join(Source, Source.id == SourceChunk.source_id)
            .filter(
                SourceChunk.deleted_at.is_(None),
                Source.deleted_at.is_(None),
                Source.is_active.is_(True),
            )
        )
        if source_id_list:
            db_query = db_query.filter(Source.id.in_(source_id_list))
        rows = db_query.limit(MAX_CHUNKS_SCANNED).all()
        target = embedding_service.embed(query)
        hits: List[RetrievalHit] = []
        for chunk, source in rows:
            vector = embedding_service.from_json(chunk.embedding)
            if not vector:
                vector = embedding_service.embed(chunk.content)
            score = embedding_service.cosine(target, vector)
            if score >= min_score:
                hits.append(RetrievalHit(chunk=chunk, source=source, score=score))
        hits.sort(key=lambda hit: (-hit.score, hit.chunk.chunk_index))
        return hits[:limit]
