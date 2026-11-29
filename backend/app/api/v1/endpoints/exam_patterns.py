"""Exam pattern endpoints."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.exam_pattern import ExamPatternCreate, ExamPatternOut, ExamPatternUpdate
from app.services.exam_pattern_service import ExamPatternService

router = APIRouter()


def get_pattern_service(db: Session = Depends(get_db)) -> ExamPatternService:
    return ExamPatternService(db)


@router.get("", response_model=List[ExamPatternOut])
def list_patterns(
    response: Response,
    exam_id: Optional[UUID] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: ExamPatternService = Depends(get_pattern_service),
    current_user: User = Depends(get_current_user),
):
    if exam_id is not None:
        items = service.list_by_exam(exam_id, skip=skip, limit=limit)
        total = service.count_by_exam(exam_id)
    else:
        items = service.patterns.get_multi(skip=skip, limit=limit)
        total = service.patterns.count()
    response.headers["X-Total-Count"] = str(total)
    return items


@router.post("", response_model=ExamPatternOut, status_code=status.HTTP_201_CREATED)
def create_pattern(
    pattern_in: ExamPatternCreate,
    service: ExamPatternService = Depends(get_pattern_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create(pattern_in)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/{pattern_id}", response_model=ExamPatternOut)
def get_pattern(
    pattern_id: UUID,
    service: ExamPatternService = Depends(get_pattern_service),
    current_user: User = Depends(get_current_user),
):
    pattern = service.get(pattern_id)
    if pattern is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pattern not found")
    return pattern


@router.patch("/{pattern_id}", response_model=ExamPatternOut)
def update_pattern(
    pattern_id: UUID,
    pattern_in: ExamPatternUpdate,
    service: ExamPatternService = Depends(get_pattern_service),
    current_user: User = Depends(require_roles("administrator")),
):
    pattern = service.update(pattern_id, pattern_in)
    if pattern is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pattern not found")
    return pattern


@router.delete("/{pattern_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pattern(
    pattern_id: UUID,
    service: ExamPatternService = Depends(get_pattern_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if not service.delete(pattern_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pattern not found")
    return None
