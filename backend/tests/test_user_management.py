"""User search, editing, role assignment and custom role management."""
PASSWORD = "ManagedPass123"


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


def _token(client, email, password=PASSWORD):
    resp = _login(client, email, password)
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _role_id(client, headers, name):
    roles = client.get("/api/v1/roles", headers=headers).json()
    return next(role["id"] for role in roles if role["name"] == name)


def test_user_search_and_filters(client, admin_auth):
    _create(client, admin_auth, "alice.search@example.com", display_alias="Alice")
    _create(client, admin_auth, "bob.search@example.com", display_alias="Bob")
    created = _create(client, admin_auth, "carol.search@example.com", display_alias="Carol")
    assert created.status_code == 201

    by_email = client.get("/api/v1/users?q=alice", headers=admin_auth)
    assert by_email.status_code == 200
    assert [u["email"] for u in by_email.json()] == ["alice.search@example.com"]
    assert by_email.headers["X-Total-Count"] == "1"

    by_alias = client.get("/api/v1/users?q=Bob", headers=admin_auth)
    assert [u["email"] for u in by_alias.json()] == ["bob.search@example.com"]

    admins = client.get("/api/v1/users?role=administrator", headers=admin_auth)
    assert admins.status_code == 200
    assert all("administrator" in u["roles"] for u in admins.json())

    carol_id = created.json()["id"]
    deactivated = client.patch(
        f"/api/v1/users/{carol_id}", headers=admin_auth, json={"is_active": False}
    )
    assert deactivated.status_code == 200
    inactive = client.get("/api/v1/users?is_active=false", headers=admin_auth)
    assert [u["id"] for u in inactive.json()] == [carol_id]

    paged = client.get("/api/v1/users?skip=1&limit=1", headers=admin_auth)
    assert len(paged.json()) == 1
    assert int(paged.headers["X-Total-Count"]) >= 4


def test_edit_user_and_reset_password(client, admin_auth):
    created = _create(client, admin_auth, "edit.me@example.com")
    user_id = created.json()["id"]

    patched = client.patch(
        f"/api/v1/users/{user_id}",
        headers=admin_auth,
        json={
            "email": "edited.me@example.com",
            "display_alias": "Edited",
            "password": "NewManagedPass123",
        },
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["email"] == "edited.me@example.com"
    assert patched.json()["display_alias"] == "Edited"

    assert _login(client, "edit.me@example.com").status_code == 401
    assert _login(client, "edited.me@example.com", "NewManagedPass123").status_code == 200

    duplicate = client.patch(
        f"/api/v1/users/{user_id}",
        headers=admin_auth,
        json={"email": "phase2-admin@example.com"},
    )
    assert duplicate.status_code == 409

    self_deactivate = client.patch(
        f"/api/v1/users/{created.json()['id']}",
        headers=admin_auth,
        json={"is_active": False},
    )
    assert self_deactivate.status_code == 200


def test_self_service_edit_is_restricted(client, admin_auth):
    _create(client, admin_auth, "self.edit@example.com")
    auth = _token(client, "self.edit@example.com")
    me = client.get("/api/v1/auth/me", headers=auth).json()

    alias = client.patch(
        f"/api/v1/users/{me['id']}", headers=auth, json={"display_alias": "Self"}
    )
    assert alias.status_code == 200

    forbidden = client.patch(
        f"/api/v1/users/{me['id']}", headers=auth, json={"is_active": False}
    )
    assert forbidden.status_code == 403


def test_custom_roles_and_assignment(client, admin_auth):
    created_role = client.post(
        "/api/v1/roles",
        headers=admin_auth,
        json={"name": "content_auditor", "description": "Reviews content"},
    )
    assert created_role.status_code == 201, created_role.text
    role_id = created_role.json()["id"]
    assert created_role.json()["is_system"] is False

    assert (
        client.post(
            "/api/v1/roles",
            headers=admin_auth,
            json={"name": "content_auditor"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/v1/roles", headers=admin_auth, json={"name": "Bad Name"}
        ).status_code
        == 422
    )

    updated_role = client.patch(
        f"/api/v1/roles/{role_id}",
        headers=admin_auth,
        json={"name": "content_reviewer", "description": "Updated"},
    )
    assert updated_role.status_code == 200, updated_role.text
    assert updated_role.json()["name"] == "content_reviewer"
    assert updated_role.json()["description"] == "Updated"
    assert (
        client.patch(
            f"/api/v1/roles/{role_id}",
            headers=admin_auth,
            json={"name": "student"},
        ).status_code
        == 409
    )

    user = _create(client, admin_auth, "auditor.user@example.com")
    user_id = user.json()["id"]
    assigned = client.post(
        f"/api/v1/users/{user_id}/roles",
        headers=admin_auth,
        json={"role_id": role_id},
    )
    assert assigned.status_code == 200, assigned.text
    assert set(assigned.json()["roles"]) == {"student", "content_reviewer"}

    user_roles = client.get(f"/api/v1/users/{user_id}/roles", headers=admin_auth)
    assert user_roles.status_code == 200
    assert {role["name"] for role in user_roles.json()} == {"student", "content_reviewer"}

    auth = _token(client, "auditor.user@example.com")
    me = client.get("/api/v1/auth/me", headers=auth).json()
    assert "content_reviewer" in me["roles"]

    assigned_delete = client.delete(
        f"/api/v1/roles/{role_id}", headers=admin_auth
    )
    assert assigned_delete.status_code == 409

    removed = client.delete(
        f"/api/v1/users/{user_id}/roles/{role_id}", headers=admin_auth
    )
    assert removed.status_code == 200
    assert removed.json()["roles"] == ["student"]

    assert client.delete(f"/api/v1/roles/{role_id}", headers=admin_auth).status_code == 204

    system_role = _role_id(client, admin_auth, "administrator")
    assert (
        client.delete(f"/api/v1/roles/{system_role}", headers=admin_auth).status_code
        == 409
    )


def test_role_assignment_guards(client, admin_auth):
    created = _create(client, admin_auth, "guarded@example.com")
    user_id = created.json()["id"]
    auth = _token(client, "guarded@example.com")
    reviewer_role = _role_id(client, admin_auth, "question_reviewer")

    forbidden = client.post(
        f"/api/v1/users/{user_id}/roles",
        headers=auth,
        json={"role_id": reviewer_role},
    )
    assert forbidden.status_code == 403

    admin_role = _role_id(client, admin_auth, "administrator")
    me = client.get("/api/v1/auth/me", headers=admin_auth).json()
    own = client.delete(
        f"/api/v1/users/{me['id']}/roles/{admin_role}", headers=admin_auth
    )
    assert own.status_code == 409

    missing_role = client.post(
        f"/api/v1/users/{user_id}/roles",
        headers=admin_auth,
        json={"role_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert missing_role.status_code == 404
