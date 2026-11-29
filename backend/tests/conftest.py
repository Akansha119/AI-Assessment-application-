"""Pytest configuration: SQLite in-memory DB override for FastAPI dependency."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import Base, get_db, SessionLocal  # noqa: F401
from app.main import app

SQLITE_URL = "sqlite:////tmp/assessiq_pytest.db"


@pytest.fixture(scope="function")
def db_session():
    # Import all models so Base.metadata is fully populated.
    import app.models  # noqa: F401

    engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    # Seed system roles for RBAC tests
    from app.models.role import Role

    test_session = SessionLocal(bind=engine)
    try:
        for name in ["student", "administrator", "question_reviewer", "ai_service"]:
            if not test_session.query(Role).filter(Role.name == name).first():
                test_session.add(Role(name=name, is_system=True))
        test_session.commit()
    finally:
        test_session.close()
    SessionLocal.configure(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()
        SessionLocal.configure(bind=None)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _user_with_role(db, email: str, role_name: str):
    """Create a user carrying a single role and return bearer headers."""
    from app.core.security import create_access_token
    from app.models.role import Role
    from app.models.user import User
    from app.models.user_role import UserRole

    role = db.query(Role).filter(Role.name == role_name).first()
    assert role is not None, f"seeded role {role_name!r} missing"
    user = User(email=email, password_hash="x", display_alias=email.split("@")[0])
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    token = create_access_token(data={"sub": str(user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_auth(db_session):
    """Bearer headers for a freshly created administrator."""
    return _user_with_role(db_session, "phase2-admin@example.com", "administrator")


@pytest.fixture
def student_auth(db_session):
    """Bearer headers for a freshly created student."""
    return _user_with_role(db_session, "phase2-student@example.com", "student")


@pytest.fixture
def reviewer_auth(db_session):
    """Bearer headers for a freshly created question reviewer."""
    return _user_with_role(db_session, "phase3-reviewer@example.com", "question_reviewer")


@pytest.fixture
def exam_id(client, admin_auth):
    """An existing exam created through the API."""
    resp = client.post(
        "/api/v1/exams",
        json={"code": "DSSSB", "name": "Delhi Subordinate Services"},
        headers=admin_auth,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


@pytest.fixture
def subject_id(client, admin_auth):
    """An existing subject created through the API."""
    resp = client.post(
        "/api/v1/subjects",
        json={"code": "CS", "name": "Computer Science"},
        headers=admin_auth,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]
