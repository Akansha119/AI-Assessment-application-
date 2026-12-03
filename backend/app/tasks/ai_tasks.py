"""Celery tasks for AI question generation."""
from app.core.database import SessionLocal
from app.models.ai import AIQuestionGenerationJob
from app.models.user import User
from app.services.ai_service import AIService
from app.tasks.celery_app import celery_app


@celery_app.task(name="ai.generate_questions")
def generate_questions_task(job_id: str) -> str:
    db = SessionLocal()
    try:
        job = db.query(AIQuestionGenerationJob).filter(
            AIQuestionGenerationJob.id == job_id
        ).first()
        if job is None:
            return "missing"
        user = (
            db.query(User).filter(User.id == job.requested_by).first()
            if job.requested_by
            else None
        )
        service = AIService(db)
        service.run_generation_job(job.id, user)
        return "completed"
    finally:
        db.close()
