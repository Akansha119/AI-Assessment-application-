"""Initialize database schema and seed system roles (dev helper)."""
from app.core.database import Base, SessionLocal, engine
import app.models  # noqa: F401  register metadata
from app.main import seed_default_roles
from app.models.role import Role


def main() -> None:
    Base.metadata.create_all(engine)
    seed_default_roles()
    db = SessionLocal()
    try:
        roles = [r.name for r in db.query(Role).all()]
    finally:
        db.close()
    print(f"DB ready. Roles: {roles}")


if __name__ == "__main__":
    main()
