"""Seed local dev users with roles (idempotent)."""
from app.core.database import SessionLocal, engine, Base
from app.main import seed_default_roles
from app.models.role import Role
from app.models.user import User
from app.core.security import get_password_hash
import app.models  # noqa: F401


USERS = [
    ("admin@example.com", "AdminPass123", "admin", ["administrator"]),
    ("demo@example.com", "DemoPass123", "demo", ["student"]),
]


def main() -> None:
    Base.metadata.create_all(engine)
    seed_default_roles()
    db = SessionLocal()
    try:
        for email, password, alias, role_names in USERS:
            user = db.query(User).filter(User.email == email).first()
            if not user:
                user = User(
                    email=email,
                    password_hash=get_password_hash(password),
                    display_alias=alias,
                    is_active=True,
                )
                db.add(user)
                db.flush()
            for role_name in role_names:
                role = db.query(Role).filter(Role.name == role_name).first()
                if role and role not in user.roles:
                    user.roles.append(role)
            db.commit()
            print(f"Ready: {email} / {password} roles={role_names}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
