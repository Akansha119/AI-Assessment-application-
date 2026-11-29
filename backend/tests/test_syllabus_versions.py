"""Syllabus version API tests (Phase 2)."""


def _create_syllabus(client, headers, exam_id, version, title="Syllabus", **extra):
    return client.post(
        "/api/v1/syllabus-versions",
        json={
            "exam_id": exam_id,
            "version": version,
            "title": title,
            "effective_from": "2026-01-01",
            **extra,
        },
        headers=headers,
    )


def test_create_syllabus_version(client, admin_auth, exam_id):
    resp = _create_syllabus(client, admin_auth, exam_id, "2026.1")
    assert resp.status_code == 201, resp.text
    assert resp.json()["version"] == "2026.1"
    assert resp.json()["is_active"] is True


def test_create_syllabus_student_forbidden(client, student_auth, exam_id):
    resp = _create_syllabus(client, student_auth, exam_id, "2026.1")
    assert resp.status_code == 403, resp.text


def test_duplicate_version_conflict(client, admin_auth, exam_id):
    assert _create_syllabus(client, admin_auth, exam_id, "2026.1").status_code == 201
    resp = _create_syllabus(client, admin_auth, exam_id, "2026.1")
    assert resp.status_code == 409, resp.text


def test_unknown_exam_404(client, admin_auth):
    resp = client.post(
        "/api/v1/syllabus-versions",
        json={
            "exam_id": "00000000-0000-0000-0000-000000000003",
            "version": "2026.1",
            "title": "Syllabus",
        },
        headers=admin_auth,
    )
    assert resp.status_code == 404, resp.text


def test_activate_switches_active_version(client, admin_auth, exam_id):
    first = _create_syllabus(client, admin_auth, exam_id, "2026.1")
    second = _create_syllabus(
        client, admin_auth, exam_id, "2026.2", is_active=False
    )
    assert first.json()["is_active"] is True
    assert second.json()["is_active"] is False

    resp = client.post(
        f"/api/v1/syllabus-versions/{second.json()['id']}/activate",
        headers=admin_auth,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["is_active"] is True

    listed = client.get(f"/api/v1/syllabus-versions?exam_id={exam_id}", headers=admin_auth)
    active = {s["version"]: s["is_active"] for s in listed.json()}
    assert active == {"2026.1": False, "2026.2": True}


def test_update_and_delete_syllabus(client, admin_auth, exam_id):
    created = _create_syllabus(client, admin_auth, exam_id, "2026.1")
    syllabus_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/syllabus-versions/{syllabus_id}",
        json={"title": "Revised syllabus"},
        headers=admin_auth,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["title"] == "Revised syllabus"

    deleted = client.delete(
        f"/api/v1/syllabus-versions/{syllabus_id}", headers=admin_auth
    )
    assert deleted.status_code == 204, deleted.text
    assert (
        client.get(
            f"/api/v1/syllabus-versions/{syllabus_id}", headers=admin_auth
        ).status_code
        == 404
    )
