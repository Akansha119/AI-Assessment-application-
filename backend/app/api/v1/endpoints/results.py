"""Result endpoints: history, detailed review and analytics."""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.assessment import ResultAnalyticsOut, ResultDetailOut, ResultOut
from app.services.assessment_service import AssessmentService

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> AssessmentService:
    return AssessmentService(db)


def _raise_http(exc: Exception):
    if isinstance(exc, LookupError):
        raise HTTPException(status_code=404, detail=str(exc))
    raise HTTPException(status_code=409, detail=str(exc))


def _is_admin(user: User) -> bool:
    return "administrator" in {role.name for role in user.roles}


@router.get("", response_model=List[ResultOut])
def list_results(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    student_id = None if _is_admin(current_user) else current_user.id
    results = service.list_results(student_id=student_id, skip=skip, limit=limit)
    response.headers["X-Total-Count"] = str(
        service.count_results(student_id=student_id)
    )
    return [service.to_result_out(result) for result in results]


@router.get("/{result_id}", response_model=ResultDetailOut)
def get_result(
    result_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.get_result_detail(
            result_id, current_user, _is_admin(current_user)
        )
    except LookupError as exc:
        _raise_http(exc)


@router.get("/{result_id}/analytics", response_model=ResultAnalyticsOut)
def get_result_analytics(
    result_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.get_result_analytics(
            result_id, current_user, _is_admin(current_user)
        )
    except LookupError as exc:
        _raise_http(exc)
