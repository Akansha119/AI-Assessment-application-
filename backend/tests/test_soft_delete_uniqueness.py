"""Soft-deleted records must not block re-use of their unique values.

Regression tests for the plain-unique-index + soft-delete bug: deleting a
subject/exam/role/user and then creating another one with the same code/name/
email used to fail with HTTP 500 (IntegrityError).
"""


def test_subject_code_reusable_after_delete(client, admin_auth):
    created = client.post(
        "/api/v1/subjects",
        json={"code": "REUSE-S", "name": "First"},
        headers=admin_auth,
    )
    assert created.status_code == 201, created.text
    deleted = client.delete(
        f"/api/v1/subjects/{created.json()['id']}", headers=admin_auth
    )
    assert deleted.status_code == 204, deleted.text

    again = client.post(
        "/api/v1/subjects",
        json={"code": "REUSE-S", "name": "Second"},
        headers=admin_auth,
    )
    assert again.status_code == 201, again.text
    assert again.json()["name"] == "Second"


def test_exam_code_reusable_after_delete(client, admin_auth):
    created = client.post(
        "/api/v1/exams",
        json={"code": "REUSE-E", "name": "First exam"},
        headers=admin_auth,
    )
    assert created.status_code == 201, created.text
    deleted = client.delete(
        f"/api/v1/exams/{created.json()['id']}", headers=admin_auth
    )
    assert deleted.status_code == 204, deleted.text

    again = client.post(
        "/api/v1/exams",
        json={"code": "REUSE-E", "name": "Second exam"},
        headers=admin_auth,
    )
    assert again.status_code == 201, again.text
    assert again.json()["name"] == "Second exam"


def test_role_name_reusable_after_delete(client, admin_auth):
    created = client.post(
        "/api/v1/roles", json={"name": "auditor"}, headers=admin_auth
    )
    assert created.status_code == 201, created.text
    deleted = client.delete(
        f"/api/v1/roles/{created.json()['id']}", headers=admin_auth
    )
    assert deleted.status_code == 204, deleted.text

    again = client.post(
        "/api/v1/roles", json={"name": "auditor"}, headers=admin_auth
    )
    assert again.status_code == 201, again.text


def test_user_email_reusable_after_deactivation(client, admin_auth):
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": "reuse@example.com", "password": "Secret1234"},
    )
    assert registered.status_code == 201, registered.text
    user_id = registered.json()["id"]
    deleted = client.delete(f"/api/v1/users/{user_id}", headers=admin_auth)
    assert deleted.status_code == 204, deleted.text

    again = client.post(
        "/api/v1/auth/register",
        json={"email": "reuse@example.com", "password": "Secret1234"},
    )
    assert again.status_code == 201, again.text


def test_duplicate_live_values_still_conflict(client, admin_auth):
    assert (
        client.post(
            "/api/v1/subjects",
            json={"code": "LIVE-S", "name": "One"},
            headers=admin_auth,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/subjects",
            json={"code": "LIVE-S", "name": "Two"},
            headers=admin_auth,
        ).status_code
        == 409
    )

    assert (
        client.post(
            "/api/v1/exams",
            json={"code": "LIVE-E", "name": "One"},
            headers=admin_auth,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/exams",
            json={"code": "LIVE-E", "name": "Two"},
            headers=admin_auth,
        ).status_code
        == 409
    )


def test_unique_violation_returns_409_not_500(client, admin_auth, monkeypatch):
    """A constraint hit that bypasses service pre-checks must not surface as a 500.

    Simulates the race/TOCTOU case by making the service-level duplicate check
    miss, leaving the database to reject the insert.
    """
    from app.repositories.subject_repository import SubjectRepository

    created = client.post(
        "/api/v1/subjects",
        json={"code": "RACE-S", "name": "One"},
        headers=admin_auth,
    )
    assert created.status_code == 201, created.text

    monkeypatch.setattr(SubjectRepository, "get_by_code", lambda self, code: None)

    duplicate = client.post(
        "/api/v1/subjects",
        json={"code": "RACE-S", "name": "Two"},
        headers=admin_auth,
    )
    assert duplicate.status_code == 409, duplicate.text
    assert "unique" in duplicate.json()["detail"].lower()
