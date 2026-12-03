"""AI endpoints: RAG question generation, tutor chat and usage."""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.ai.base import AIProviderError
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User
from app.permissions import has_permission
from app.schemas.ai import (
    AIChatRequest,
    AIChatResponse,
    AIUsageOut,
    ConversationDetailOut,
    ConversationOut,
    QuestionGenerationJobOut,
    QuestionGenerationRequest,
)
from app.services.ai_service import AIService
from app.services.rate_limit import rate_limiter

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> AIService:
    return AIService(db)


def _enforce_rate_limit(user: User, scope: str) -> None:
    if not rate_limiter.allow(
        f"{scope}:{user.id}", settings.ai_rate_limit_per_min
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="AI rate limit exceeded. Please wait a minute and retry.",
            headers={"Retry-After": "60"},
        )


@router.post(
    "/generate-questions",
    response_model=QuestionGenerationJobOut,
    status_code=status.HTTP_201_CREATED,
)
def generate_questions(
    payload: QuestionGenerationRequest,
    service: AIService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator", "ai_service")),
):
    _enforce_rate_limit(current_user, "ai:generate")
    try:
        job = service.create_generation_job(payload, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return service.job_out(job)


@router.get("/generation-jobs", response_model=List[QuestionGenerationJobOut])
def list_generation_jobs(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    service: AIService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator", "ai_service")),
):
    jobs = service.list_jobs(skip=skip, limit=limit)
    response.headers["X-Total-Count"] = str(service.jobs.count())
    return [service.job_out(job) for job in jobs]


@router.get(
    "/generation-jobs/{job_id}", response_model=QuestionGenerationJobOut
)
def get_generation_job(
    job_id: UUID,
    service: AIService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator", "ai_service")),
):
    job = service.jobs.get(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Generation job not found"
        )
    return service.job_out(job)


@router.post(
    "/generation-jobs/{job_id}/run", response_model=QuestionGenerationJobOut
)
def run_generation_job(
    job_id: UUID,
    service: AIService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator", "ai_service")),
):
    _enforce_rate_limit(current_user, "ai:generate")
    try:
        job = service.run_generation_job(job_id, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return service.job_out(job)


@router.get("/usage", response_model=AIUsageOut)
def ai_usage(
    service: AIService = Depends(get_service),
    current_user: User = Depends(require_roles("administrator", "ai_service")),
):
    return service.usage()


@router.post("/chat", response_model=AIChatResponse)
def chat(
    payload: AIChatRequest,
    service: AIService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    roles = {role.name for role in current_user.roles}
    if not has_permission(roles, "ai:chat"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
        )
    _enforce_rate_limit(current_user, "ai:chat")
    try:
        return service.chat(payload, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except AIProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))


@router.get("/conversations", response_model=List[ConversationOut])
def list_conversations(
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    service: AIService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    conversations = service.list_conversations(current_user, skip=skip, limit=limit)
    response.headers["X-Total-Count"] = str(len(conversations))
    return conversations


@router.get(
    "/conversations/{conversation_id}", response_model=ConversationDetailOut
)
def get_conversation(
    conversation_id: UUID,
    service: AIService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return service.conversation_detail(conversation_id, current_user)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.delete(
    "/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_conversation(
    conversation_id: UUID,
    service: AIService = Depends(get_service),
    current_user: User = Depends(get_current_user),
):
    if not service.delete_conversation(conversation_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )
