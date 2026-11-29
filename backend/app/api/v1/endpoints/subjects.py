"""Subject endpoints."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.subject import SubjectCreate, SubjectOut, SubjectUpdate
from app.services.subject_service import SubjectService

router = APIRouter()


def get_subject_service(db: Session = Depends(get_db)) -> SubjectService:
    return SubjectService(db)


@router.get("", response_model=List[SubjectOut])
def list_subjects(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: SubjectService = Depends(get_subject_service),
    current_user: User = Depends(get_current_user),
):
    items = service.list_subjects(skip=skip, limit=limit)
    response.headers["X-Total-Count"] = str(service.count_subjects())
    return items


@router.post("", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(
    subject_in: SubjectCreate,
    service: SubjectService = Depends(get_subject_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create(subject_in)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{subject_id}", response_model=SubjectOut)
def get_subject(
    subject_id: UUID,
    service: SubjectService = Depends(get_subject_service),
    current_user: User = Depends(get_current_user),
):
    subject = service.get(subject_id)
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")
    return subject


@router.patch("/{subject_id}", response_model=SubjectOut)
def update_subject(
    subject_id: UUID,
    subject_in: SubjectUpdate,
    service: SubjectService = Depends(get_subject_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        subject = service.update(subject_id, subject_in)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if subject is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")
    return subject


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(
    subject_id: UUID,
    service: SubjectService = Depends(get_subject_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if not service.deactivate(subject_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found")
    return None
