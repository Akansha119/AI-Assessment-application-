"""Attempt endpoints: start, autosave, review flags, submit, result."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.assessment import (
    AnswerOut,
    AnswerSaveIn,
    AttemptOut,
    ResultOut,
    ReviewFlagIn,
)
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


@router.post("", response_model=AttemptOut, status_code=201)
def start_attempt(
    test_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.start_attempt(test_id, current_user)
    except (LookupError, ValueError) as exc:
        _raise_http(exc)


@router.get("/{attempt_id}", response_model=AttemptOut)
def get_attempt(
    attempt_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.get_attempt(attempt_id, current_user, _is_admin(current_user))
    except LookupError as exc:
        _raise_http(exc)


@router.post("/{attempt_id}/answers", response_model=AnswerOut)
def save_answer(
    attempt_id: UUID,
    payload: AnswerSaveIn,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.save_answer(
            attempt_id, payload, current_user, _is_admin(current_user)
        )
    except (LookupError, ValueError) as exc:
        _raise_http(exc)


@router.patch("/{attempt_id}/review-flag", response_model=AnswerOut)
def set_review_flag(
    attempt_id: UUID,
    payload: ReviewFlagIn,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.set_review_flag(
            attempt_id, payload, current_user, _is_admin(current_user)
        )
    except (LookupError, ValueError) as exc:
        _raise_http(exc)


@router.post("/{attempt_id}/submit", response_model=ResultOut)
def submit_attempt(
    attempt_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.submit_attempt(
            attempt_id, current_user, _is_admin(current_user)
        )
    except (LookupError, ValueError) as exc:
        _raise_http(exc)


@router.get("/{attempt_id}/result", response_model=ResultOut)
def get_attempt_result(
    attempt_id: UUID,
    service: AssessmentService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.get_attempt_result(
            attempt_id, current_user, _is_admin(current_user)
        )
    except LookupError as exc:
        _raise_http(exc)
