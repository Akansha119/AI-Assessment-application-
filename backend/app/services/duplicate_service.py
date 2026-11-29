"""Duplicate detection: exact, normalized, trigram and semantic similarity."""
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.question_repository import (
    QuestionEmbeddingRepository,
    QuestionVersionRepository,
)
from app.services.embedding_service import (
    embedding_service,
    exact_hash,
    normalize_text,
    normalized_hash,
    trigram_similarity,
)


class DuplicateService:
    def __init__(self, db: Session):
        self.db = db
        self.versions = QuestionVersionRepository(db)
        self.embeddings = QuestionEmbeddingRepository(db)

    def check(
        self,
        exam_id: UUID,
        text: str,
        exclude_version_id: Optional[UUID] = None,
        threshold: float = 0.6,
        limit: int = 5,
    ) -> dict:
        target_exact = exact_hash(text)
        target_normalized = normalized_hash(text)
        target_vector = embedding_service.embed(text)
        target_norm_text = normalize_text(text)

        matches = []
        for version in self.versions.comparable_versions(
            exam_id, exclude_version_id=exclude_version_id
        ):
            exact = exact_hash(version.question_text) == target_exact
            normalized = (
                normalized_hash(version.question_text) == target_normalized
            )
            trigram = trigram_similarity(target_norm_text, version.question_text)
            stored = self.embeddings.get_by_version(version.id)
            vector = (
                embedding_service.from_json(stored.embedding)
                if stored
                else embedding_service.embed(version.question_text)
            )
            semantic = embedding_service.cosine(target_vector, vector)
            if normalized:
                score, method = 1.0, "normalized"
            elif trigram >= semantic:
                score, method = trigram, "trigram"
            else:
                score, method = semantic, "semantic"
            if exact:
                score, method = 1.0, "exact"
            if score < threshold and not exact:
                continue
            matches.append(
                {
                    "question_id": version.question_id,
                    "version_id": version.id,
                    "question_text": version.question_text[:500],
                    "status": version.question.status if version.question else "",
                    "score": round(float(score), 4),
                    "method": method,
                    "exact": exact,
                    "normalized": normalized,
                }
            )

        matches.sort(key=lambda item: item["score"], reverse=True)
        return {
            "checked_text_hash": target_exact,
            "normalized_hash": target_normalized,
            "matches": matches[:limit],
        }
