"""Deactivated exams/subjects stay recoverable through admin listings."""


def test_deactivated_exam_listing_and_restore(client, admin_auth, student_auth):
    created = client.post(
        "/api/v1/exams",
        headers=admin_auth,
        json={"code": "DEACT-EXAM", "name": "Deactivated Exam"},
    )
    assert created.status_code == 201, created.text
    exam_id = created.json()["id"]

    assert client.delete(f"/api/v1/exams/{exam_id}", headers=admin_auth).status_code == 204

    active = client.get("/api/v1/exams", headers=admin_auth)
    assert active.status_code == 200
    assert exam_id not in [item["id"] for item in active.json()]

    deactivated = client.get("/api/v1/exams?state=deactivated", headers=admin_auth)
    assert deactivated.status_code == 200
    assert [item["id"] for item in deactivated.json()] == [exam_id]
    assert deactivated.headers["X-Total-Count"] == "1"

    forbidden = client.get("/api/v1/exams?state=deactivated", headers=student_auth)
    assert forbidden.status_code == 403

    restored = client.post(f"/api/v1/exams/{exam_id}/restore", headers=admin_auth)
    assert restored.status_code == 200, restored.text
    assert restored.json()["id"] == exam_id

    active_again = client.get("/api/v1/exams", headers=admin_auth)
    assert exam_id in [item["id"] for item in active_again.json()]
    assert (
        client.get("/api/v1/exams?state=deactivated", headers=admin_auth).json() == []
    )


def test_deactivated_subject_listing_and_restore(client, admin_auth, student_auth):
    created = client.post(
        "/api/v1/subjects",
        headers=admin_auth,
        json={"code": "DEACT-SUB", "name": "Deactivated Subject"},
    )
    assert created.status_code == 201, created.text
    subject_id = created.json()["id"]

    topic = client.post(
        "/api/v1/topics",
        headers=admin_auth,
        json={"subject_id": subject_id, "name": "Topic"},
    )
    assert topic.status_code == 201, topic.text
    topic_id = topic.json()["id"]

    assert (
        client.delete(f"/api/v1/subjects/{subject_id}", headers=admin_auth).status_code
        == 204
    )

    active = client.get("/api/v1/subjects", headers=admin_auth)
    assert subject_id not in [item["id"] for item in active.json()]

    deactivated = client.get(
        "/api/v1/subjects?state=deactivated", headers=admin_auth
    )
    assert deactivated.status_code == 200
    assert [item["id"] for item in deactivated.json()] == [subject_id]

    forbidden = client.get(
        "/api/v1/subjects?state=deactivated", headers=student_auth
    )
    assert forbidden.status_code == 403

    restored = client.post(f"/api/v1/subjects/{subject_id}/restore", headers=admin_auth)
    assert restored.status_code == 200, restored.text

    active_again = client.get("/api/v1/subjects", headers=admin_auth)
    assert subject_id in [item["id"] for item in active_again.json()]

    topics = client.get(f"/api/v1/topics?subject_id={subject_id}", headers=admin_auth)
    assert topics.status_code == 200
    assert [item["id"] for item in topics.json()] == [topic_id]


def test_restore_conflict_when_code_reused(client, admin_auth):
    first = client.post(
        "/api/v1/exams",
        headers=admin_auth,
        json={"code": "REUSED", "name": "Old"},
    )
    old_id = first.json()["id"]
    assert client.delete(f"/api/v1/exams/{old_id}", headers=admin_auth).status_code == 204

    second = client.post(
        "/api/v1/exams",
        headers=admin_auth,
        json={"code": "REUSED", "name": "New"},
    )
    assert second.status_code == 201, second.text

    conflict = client.post(f"/api/v1/exams/{old_id}/restore", headers=admin_auth)
    assert conflict.status_code == 409

    subject = client.post(
        "/api/v1/subjects",
        headers=admin_auth,
        json={"code": "REUSED-SUB", "name": "Old subject"},
    )
    old_subject_id = subject.json()["id"]
    assert (
        client.delete(
            f"/api/v1/subjects/{old_subject_id}", headers=admin_auth
        ).status_code
        == 204
    )
    assert (
        client.post(
            "/api/v1/subjects",
            headers=admin_auth,
            json={"code": "REUSED-SUB", "name": "New subject"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/subjects/{old_subject_id}/restore", headers=admin_auth
        ).status_code
        == 409
    )
