"""API v1 router aggregation."""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    ai,
    analytics,
    attempts,
    auth,
    exam_patterns,
    exam_subjects,
    exams,
    gamification,
    question_reviews,
    questions,
    results,
    roles,
    sources,
    subjects,
    syllabus_versions,
    tests,
    topics,
    users,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(roles.router, prefix="/roles", tags=["roles"])
api_router.include_router(exams.router, prefix="/exams", tags=["exams"])
api_router.include_router(
    exam_patterns.router, prefix="/exam-patterns", tags=["exam-patterns"]
)
api_router.include_router(
    exam_subjects.router, prefix="/exam-subjects", tags=["exam-subjects"]
)
api_router.include_router(subjects.router, prefix="/subjects", tags=["subjects"])
api_router.include_router(topics.router, prefix="/topics", tags=["topics"])
api_router.include_router(
    syllabus_versions.router, prefix="/syllabus-versions", tags=["syllabus-versions"]
)

api_router.include_router(sources.router, prefix="/sources", tags=["sources"])
api_router.include_router(questions.router, prefix="/questions", tags=["questions"])
api_router.include_router(
    question_reviews.router, prefix="/question-reviews", tags=["question-reviews"]
)

api_router.include_router(tests.router, prefix="/tests", tags=["tests"])
api_router.include_router(attempts.router, prefix="/attempts", tags=["attempts"])
api_router.include_router(results.router, prefix="/results", tags=["results"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(
    gamification.router, prefix="/gamification", tags=["gamification"]
)
