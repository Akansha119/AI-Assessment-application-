"""Exam pattern API tests (Phase 2)."""


def test_create_pattern_admin(client, admin_auth, exam_id):
    resp = client.post(
        "/api/v1/exam-patterns",
        json={
            "exam_id": exam_id,
            "name": "Prelims",
            "total_questions": 100,
            "marks_per_correct": 2.0,
            "negative_marking_penalty": 0.5,
            "duration_minutes": 120,
            "is_default": True,
        },
        headers=admin_auth,
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["name"] == "Prelims"
    assert body["total_questions"] == 100
    assert body["is_default"] is True


def test_create_pattern_student_forbidden(client, student_auth, exam_id):
    resp = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Prelims"},
        headers=student_auth,
    )
    assert resp.status_code == 403, resp.text


def test_create_pattern_unknown_exam_404(client, admin_auth):
    resp = client.post(
        "/api/v1/exam-patterns",
        json={
            "exam_id": "00000000-0000-0000-0000-000000000001",
            "name": "Prelims",
        },
        headers=admin_auth,
    )
    assert resp.status_code == 404, resp.text


def test_list_patterns_by_exam(client, admin_auth, exam_id):
    client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Prelims"},
        headers=admin_auth,
    )
    client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Mains"},
        headers=admin_auth,
    )
    resp = client.get(f"/api/v1/exam-patterns?exam_id={exam_id}", headers=admin_auth)
    assert resp.status_code == 200, resp.text
    names = {p["name"] for p in resp.json()}
    assert names == {"Prelims", "Mains"}


def test_default_pattern_is_unique_per_exam(client, admin_auth, exam_id):
    first = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Prelims", "is_default": True},
        headers=admin_auth,
    )
    assert first.status_code == 201, first.text
    second = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Mains", "is_default": True},
        headers=admin_auth,
    )
    assert second.status_code == 201, second.text

    resp = client.get(f"/api/v1/exam-patterns?exam_id={exam_id}", headers=admin_auth)
    defaults = [p["name"] for p in resp.json() if p["is_default"]]
    assert defaults == ["Mains"]


def test_update_and_delete_pattern(client, admin_auth, exam_id):
    created = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Prelims", "duration_minutes": 90},
        headers=admin_auth,
    )
    pattern_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/exam-patterns/{pattern_id}",
        json={"duration_minutes": 120},
        headers=admin_auth,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["duration_minutes"] == 120

    deleted = client.delete(
        f"/api/v1/exam-patterns/{pattern_id}", headers=admin_auth
    )
    assert deleted.status_code == 204, deleted.text

    missing = client.get(f"/api/v1/exam-patterns/{pattern_id}", headers=admin_auth)
    assert missing.status_code == 404


def test_update_pattern_to_default_unsets_previous(client, admin_auth, exam_id):
    first = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Prelims", "is_default": True},
        headers=admin_auth,
    )
    second = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Mains"},
        headers=admin_auth,
    )
    assert first.status_code == 201 and second.status_code == 201

    promoted = client.patch(
        f"/api/v1/exam-patterns/{second.json()['id']}",
        json={"is_default": True},
        headers=admin_auth,
    )
    assert promoted.status_code == 200, promoted.text
    assert promoted.json()["is_default"] is True

    listed = client.get(f"/api/v1/exam-patterns?exam_id={exam_id}", headers=admin_auth)
    defaults = [p["name"] for p in listed.json() if p["is_default"]]
    assert defaults == ["Mains"]


def test_database_rejects_second_default_when_service_bypassed(
    client, admin_auth, exam_id, monkeypatch
):
    """The DB index must enforce one default per exam even if the service misses it."""
    from app.repositories.exam_pattern_repository import ExamPatternRepository

    first = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Prelims", "is_default": True},
        headers=admin_auth,
    )
    assert first.status_code == 201, first.text

    monkeypatch.setattr(ExamPatternRepository, "clear_default", lambda *a, **k: None)

    raced = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Mains", "is_default": True},
        headers=admin_auth,
    )
    assert raced.status_code == 409, raced.text
    assert "unique" in raced.json()["detail"].lower()


def test_default_reusable_after_default_pattern_deleted(client, admin_auth, exam_id):
    first = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Prelims", "is_default": True},
        headers=admin_auth,
    )
    assert first.status_code == 201, first.text
    assert (
        client.delete(
            f"/api/v1/exam-patterns/{first.json()['id']}", headers=admin_auth
        ).status_code
        == 204
    )

    second = client.post(
        "/api/v1/exam-patterns",
        json={"exam_id": exam_id, "name": "Mains", "is_default": True},
        headers=admin_auth,
    )
    assert second.status_code == 201, second.text
    assert second.json()["is_default"] is True
