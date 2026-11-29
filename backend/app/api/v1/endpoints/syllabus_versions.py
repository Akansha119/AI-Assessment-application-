"""Syllabus version endpoints."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.syllabus_version import (
    SyllabusVersionCreate,
    SyllabusVersionOut,
    SyllabusVersionUpdate,
)
from app.services.syllabus_version_service import SyllabusVersionService

router = APIRouter()


def get_syllabus_service(db: Session = Depends(get_db)) -> SyllabusVersionService:
    return SyllabusVersionService(db)


@router.get("", response_model=List[SyllabusVersionOut])
def list_syllabus_versions(
    response: Response,
    exam_id: Optional[UUID] = None,
    include_inactive: bool = True,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: SyllabusVersionService = Depends(get_syllabus_service),
    current_user: User = Depends(get_current_user),
):
    if exam_id is not None:
        items = service.list_by_exam(
            exam_id, include_inactive=include_inactive, skip=skip, limit=limit
        )
        total = service.count_by_exam(exam_id, include_inactive=include_inactive)
    else:
        items = service.syllabi.get_multi(skip=skip, limit=limit)
        total = service.syllabi.count()
    response.headers["X-Total-Count"] = str(total)
    return items


@router.post("", response_model=SyllabusVersionOut, status_code=status.HTTP_201_CREATED)
def create_syllabus_version(
    syllabus_in: SyllabusVersionCreate,
    service: SyllabusVersionService = Depends(get_syllabus_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create(syllabus_in)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{syllabus_id}", response_model=SyllabusVersionOut)
def get_syllabus_version(
    syllabus_id: UUID,
    service: SyllabusVersionService = Depends(get_syllabus_service),
    current_user: User = Depends(get_current_user),
):
    syllabus = service.get(syllabus_id)
    if syllabus is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Syllabus version not found"
        )
    return syllabus


@router.patch("/{syllabus_id}", response_model=SyllabusVersionOut)
def update_syllabus_version(
    syllabus_id: UUID,
    syllabus_in: SyllabusVersionUpdate,
    service: SyllabusVersionService = Depends(get_syllabus_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        syllabus = service.update(syllabus_id, syllabus_in)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if syllabus is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Syllabus version not found"
        )
    return syllabus


@router.post("/{syllabus_id}/activate", response_model=SyllabusVersionOut)
def activate_syllabus_version(
    syllabus_id: UUID,
    service: SyllabusVersionService = Depends(get_syllabus_service),
    current_user: User = Depends(require_roles("administrator")),
):
    syllabus = service.activate(syllabus_id)
    if syllabus is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Syllabus version not found"
        )
    return syllabus


@router.delete("/{syllabus_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_syllabus_version(
    syllabus_id: UUID,
    service: SyllabusVersionService = Depends(get_syllabus_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if not service.delete(syllabus_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Syllabus version not found"
        )
    return None
