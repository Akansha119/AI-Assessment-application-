"""FastAPI application factory."""
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.v1 import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.database import Base, engine, get_db
from app.models import *  # noqa: F401  ensure models registered for metadata
from app.permissions import ROLE_ADMIN, ROLE_AI_SERVICE, ROLE_REVIEWER, ROLE_STUDENT

logger = get_logger("assessiq")


def create_app() -> FastAPI:
    configure_logging(log_level=settings.log_level, log_format=settings.log_format)

    app = FastAPI(
        title="AssessIQ API",
        description="AI-powered competitive examination assessment platform",
        version="0.1.0",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Total-Count"],
    )

    @app.exception_handler(IntegrityError)
    async def integrity_exception_handler(request: Request, exc: IntegrityError):
        """Translate constraint violations into a client error instead of a 500."""
        logger.warning("integrity_error", error=str(exc.orig))
        message = str(exc.orig or exc).lower()
        if "foreign key" in message:
            detail = "Referenced record does not exist or is still in use"
        else:
            detail = "A record with the same unique value already exists"
        return JSONResponse(status_code=409, content={"detail": detail})

    @app.exception_handler(OperationalError)
    async def operational_exception_handler(request: Request, exc: OperationalError):
        """Return a retryable response while the database is briefly busy."""
        message = str(exc.orig or exc).lower()
        if "locked" in message or "busy" in message or "timeout" in message:
            logger.warning("database_busy", error=str(exc.orig))
            return JSONResponse(
                status_code=503,
                content={"detail": "The service is busy. Please retry shortly."},
                headers={"Retry-After": "1"},
            )
        logger.error("database_error", error=str(exc))
        return JSONResponse(
            status_code=500,
            content={"detail": "A database error occurred"},
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
        logger.error("database_error", error=str(exc))
        return JSONResponse(
            status_code=500,
            content={"detail": "A database error occurred"},
        )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if settings.app_env == "production":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    @app.get("/health", tags=["system"])
    def health():
        return {
            "status": "ok",
            "app": settings.app_name,
            "env": settings.app_env,
            "version": "0.1.0",
        }

    @app.get("/health/ready", tags=["system"])
    def readiness(db: Session = Depends(get_db)):
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse(
                status_code=503, content={"status": "not_ready"}
            )
        return {"status": "ready"}

    app.include_router(api_router, prefix="/api/v1")

    @app.on_event("startup")
    def on_startup() -> None:
        logger.info("application_started", env=settings.app_env)

    return app


def seed_default_roles() -> None:
    """Seed system roles. Intended to be invoked explicitly (CLI/migration), not on startup."""
    from app.core.database import SessionLocal
    from app.models.role import Role

    db = SessionLocal()
    try:
        for name in [ROLE_STUDENT, ROLE_ADMIN, ROLE_REVIEWER, ROLE_AI_SERVICE]:
            exists = db.query(Role).filter(Role.name == name).first()
            if not exists:
                db.add(Role(name=name, is_system=True))
        db.commit()
    finally:
        db.close()


app = create_app()
