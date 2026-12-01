"""Test configuration endpoints."""
from typing import List, Optional, Union
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.assessment import (
    TestCreate,
    TestDetailOut,
    TestOut,
    TestStudentDetailOut,
    TestUpdate,
)
from app.services.assessment_service import AssessmentService

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> AssessmentService:
    return AssessmentService(db)


def _raise_http(exc: Exception):
    if isinstance(exc, LookupError):
        raise HTTPException(status_code=404, detail=str(exc))
    raise HTTPException(status_code=409, detail=str(exc))


def is_staff(user: User) -> bool:
    return bool({role.name for role in user.roles} & {"administrator", "question_reviewer"})


@router.get("", response_model=List[TestOut])
def list_tests(
    response: Response,
    exam_id: Optional[UUID] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    staff = is_staff(current_user)
    tests = service.list_tests(
        exam_id=exam_id,
        status=status_filter if staff else None,
        published_only=not staff,
        skip=skip,
        limit=limit,
    )
    response.headers["X-Total-Count"] = str(
        service.count_tests(
            exam_id=exam_id,
            status=status_filter if staff else None,
            published_only=not staff,
        )
    )
    return [service.to_test_out(test) for test in tests]


@router.post("", response_model=TestOut, status_code=status.HTTP_201_CREATED)
def create_test(
    payload: TestCreate,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        test = service.create_test(payload, created_by=current_user.id)
    except (LookupError, ValueError) as exc:
        _raise_http(exc)
    return service.to_test_out(test)


@router.get("/{test_id}", response_model=Union[TestDetailOut, TestStudentDetailOut])
def get_test(
    test_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    staff = is_staff(current_user)
    try:
        test = service.get_test(test_id, published_only=not staff)
    except LookupError as exc:
        _raise_http(exc)
    if staff:
        return service.to_test_detail(test)
    return service.to_test_student_detail(test)


@router.patch("/{test_id}", response_model=TestOut)
def update_test(
    test_id: UUID,
    payload: TestUpdate,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        test = service.update_test(test_id, payload)
    except (LookupError, ValueError) as exc:
        _raise_http(exc)
    return service.to_test_out(test)


@router.post("/{test_id}/publish", response_model=TestOut)
def publish_test(
    test_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        test = service.publish_test(test_id)
    except (LookupError, ValueError) as exc:
        _raise_http(exc)
    return service.to_test_out(test)


@router.post("/{test_id}/retire", response_model=TestOut)
def retire_test(
    test_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        test = service.retire_test(test_id)
    except LookupError as exc:
        _raise_http(exc)
    return service.to_test_out(test)
