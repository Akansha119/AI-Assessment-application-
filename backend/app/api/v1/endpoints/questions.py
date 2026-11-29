"""Question bank endpoints (public view vs staff management)."""
from typing import List, Optional, Union
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.schemas.question import (
    DuplicateCheckIn,
    DuplicateCheckOut,
    QuestionCreate,
    QuestionOut,
    QuestionPublicOut,
    QuestionSourceOut,
    QuestionUpdate,
    QuestionVersionCreate,
    QuestionVersionOut,
)
from app.services.question_service import QuestionService

router = APIRouter()

STAFF_ROLES = {"administrator", "question_reviewer"}


def get_question_service(db: Session = Depends(get_db)) -> QuestionService:
    return QuestionService(db)


def is_staff(user: User) -> bool:
    return bool({role.name for role in user.roles} & STAFF_ROLES)


@router.get("", response_model=List[QuestionPublicOut])
def list_questions(
    response: Response,
    exam_id: Optional[UUID] = None,
    subject_id: Optional[UUID] = None,
    topic_id: Optional[UUID] = None,
    difficulty: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(get_current_user),
):
    filters = dict(
        exam_id=exam_id, subject_id=subject_id, topic_id=topic_id, difficulty=difficulty
    )
    questions = service.list_public(skip=skip, limit=limit, **filters)
    response.headers["X-Total-Count"] = str(service.count_public(**filters))
    return [service.to_public(question) for question in questions]


@router.get("/manage", response_model=List[QuestionOut])
def manage_questions(
    response: Response,
    exam_id: Optional[UUID] = None,
    subject_id: Optional[UUID] = None,
    topic_id: Optional[UUID] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    difficulty: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator", "question_reviewer")),
):
    filters = dict(
        exam_id=exam_id,
        subject_id=subject_id,
        topic_id=topic_id,
        status=status_filter,
        difficulty=difficulty,
    )
    questions = service.list_admin(skip=skip, limit=limit, **filters)
    response.headers["X-Total-Count"] = str(service.count_admin(**filters))
    return questions


@router.post("/duplicate-check", response_model=DuplicateCheckOut)
def duplicate_check_text(
    payload: DuplicateCheckIn,
    exam_id: UUID,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator")),
):
    if not payload.question_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="question_text is required",
        )
    return service.duplicates.check(
        exam_id,
        payload.question_text,
        threshold=payload.threshold,
        limit=payload.limit,
    )


@router.post("", response_model=QuestionOut, status_code=status.HTTP_201_CREATED)
def create_question(
    question_in: QuestionCreate,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.create(question_in, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get(
    "/{question_id}",
    response_model=Union[QuestionOut, QuestionPublicOut],
)
def get_question(
    question_id: UUID,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(get_current_user),
):
    if is_staff(current_user):
        question = service.get_admin(question_id)
        if question is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Question not found"
            )
        return question
    question = service.get_public(question_id)
    if question is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Question not found"
        )
    return service.to_public(question)


@router.patch("/{question_id}", response_model=QuestionOut)
def update_question(
    question_id: UUID,
    question_in: QuestionUpdate,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.update_draft(question_id, question_in, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post(
    "/{question_id}/versions",
    response_model=QuestionVersionOut,
    status_code=status.HTTP_201_CREATED,
)
def add_question_version(
    question_id: UUID,
    version_in: QuestionVersionCreate,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.add_version(question_id, version_in, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{question_id}/versions", response_model=List[QuestionVersionOut])
def list_question_versions(
    response: Response,
    question_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator", "question_reviewer")),
):
    if service.get_admin(question_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Question not found"
        )
    items = service.versions.list_by_question(question_id, skip=skip, limit=limit)
    response.headers["X-Total-Count"] = str(
        service.versions.count_by_question(question_id)
    )
    return items


@router.get("/{question_id}/sources", response_model=List[QuestionSourceOut])
def list_question_sources(
    question_id: UUID,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator", "question_reviewer")),
):
    question = service.get_admin(question_id)
    if question is None or question.current_version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Question not found"
        )
    return question.current_version.sources


@router.post("/{question_id}/submit", response_model=dict)
def submit_question(
    question_id: UUID,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        review = service.submit(question_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"review_id": str(review.id), "status": review.decision}


@router.post("/{question_id}/publish", response_model=QuestionOut)
def publish_question(
    question_id: UUID,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.publish(question_id, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/{question_id}/duplicate-check", response_model=DuplicateCheckOut)
def duplicate_check_question(
    question_id: UUID,
    payload: DuplicateCheckIn,
    service: QuestionService = Depends(get_question_service),
    current_user: User = Depends(require_roles("administrator")),
):
    try:
        return service.duplicate_check(question_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
