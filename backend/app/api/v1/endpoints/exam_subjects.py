"""Exam-subject mapping endpoints."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.exam_subject import ExamSubjectCreate, ExamSubjectOut, ExamSubjectUpdate
from app.services.exam_subject_service import ExamSubjectService

router = APIRouter()


def get_mapping_service(db: Session = Depends(get_db)) -> ExamSubjectService:
    return ExamSubjectService(db)


@router.get("", response_model=List[ExamSubjectOut])
def list_mappings(
    response: Response,
    exam_id: Optional[UUID] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: ExamSubjectService = Depends(get_mapping_service),
    current_user: User = Depends(get_current_user),
):
    if exam_id is not None:
        items = service.list_by_exam(exam_id, skip=skip, limit=limit)
        total = service.count_by_exam(exam_id)
    else:
        items = service.mappings.get_multi(skip=skip, limit=limit)
        total = service.mappings.count()
    response.headers["X-Total-Count"] = str(total)
    return items


@router.post("", response_model=ExamSubjectOut, status_code=status.HTTP_201_CREATED)
def create_mapping(
    mapping_in: ExamSubjectCreate,
    service: ExamSubjectService = Depends(get_mapping_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create(mapping_in)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{mapping_id}", response_model=ExamSubjectOut)
def get_mapping(
    mapping_id: UUID,
    service: ExamSubjectService = Depends(get_mapping_service),
    current_user: User = Depends(get_current_user),
):
    mapping = service.get(mapping_id)
    if mapping is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Exam-subject mapping not found"
        )
    return mapping


@router.patch("/{mapping_id}", response_model=ExamSubjectOut)
def update_mapping(
    mapping_id: UUID,
    mapping_in: ExamSubjectUpdate,
    service: ExamSubjectService = Depends(get_mapping_service),
    current_user: User = Depends(require_roles("administrator")),
):
    mapping = service.update(mapping_id, mapping_in)
    if mapping is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Exam-subject mapping not found"
        )
    return mapping


@router.delete("/{mapping_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mapping(
    mapping_id: UUID,
    service: ExamSubjectService = Depends(get_mapping_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if not service.delete(mapping_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Exam-subject mapping not found"
        )
    return None
