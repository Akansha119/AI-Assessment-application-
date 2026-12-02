"""Admin-driven user creation with explicit roles."""
PASSWORD = "CreatedPass123"


def _create(client, headers, email, role="student", **overrides):
    payload = {
        "email": email,
        "password": PASSWORD,
        "display_alias": email.split("@")[0],
        "role": role,
    }
    payload.update(overrides)
    return client.post("/api/v1/users", json=payload, headers=headers)


def _login(client, email, password=PASSWORD):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


def test_admin_creates_student_and_administrator(client, admin_auth):
    student = _create(client, admin_auth, "manual.student@example.com")
    assert student.status_code == 201, student.text
    assert student.json()["roles"] == ["student"]

    login = _login(client, "manual.student@example.com")
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    me = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me.json()["email"] == "manual.student@example.com"
    assert me.json()["roles"] == ["student"]

    admin = _create(client, admin_auth, "manual.admin@example.com", role="administrator")
    assert admin.status_code == 201, admin.text
    assert admin.json()["roles"] == ["administrator"]

    admin_login = _login(client, "manual.admin@example.com")
    admin_token = admin_login.json()["access_token"]
    users = client.get(
        "/api/v1/users", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert users.status_code == 200

    reviewer = _create(
        client, admin_auth, "manual.reviewer@example.com", role="question_reviewer"
    )
    assert reviewer.status_code == 201
    assert reviewer.json()["roles"] == ["question_reviewer"]


def test_create_user_requires_administrator(client, student_auth):
    resp = _create(client, student_auth, "blocked@example.com")
    assert resp.status_code == 403


def test_create_user_validation(client, admin_auth):
    first = _create(client, admin_auth, "duplicate@example.com")
    assert first.status_code == 201
    duplicate = _create(client, admin_auth, "duplicate@example.com")
    assert duplicate.status_code == 409

    bad_role = _create(client, admin_auth, "badrole@example.com", role="superuser")
    assert bad_role.status_code == 422

    short = _create(client, admin_auth, "short@example.com", password="short")
    assert short.status_code == 422
