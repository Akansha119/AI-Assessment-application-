"""Phase 5 analytics: student aggregates, trends and admin overview."""
from tests.helpers import create_published_question, create_test


def _topic(client, headers, subject_id, name="Algebra"):
    resp = client.post(
        "/api/v1/topics", json={"subject_id": subject_id, "name": name}, headers=headers
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _attempt(client, headers, test_id, answers):
    started = client.post(f"/api/v1/attempts?test_id={test_id}", headers=headers)
    assert started.status_code == 201, started.text
    attempt = started.json()
    by_version = {
        item["question_version_id"]: item for item in attempt["questions"]
    }
    for version_id, selected, spent in answers:
        assert version_id in by_version
        saved = client.post(
            f"/api/v1/attempts/{attempt['id']}/answers",
            json={
                "question_version_id": version_id,
                "selected_option_ids": selected,
                "time_spent_seconds": spent,
            },
            headers=headers,
        )
        assert saved.status_code == 200, saved.text
    submitted = client.post(
        f"/api/v1/attempts/{attempt['id']}/submit", headers=headers
    )
    assert submitted.status_code == 200, submitted.text
    return submitted.json()


def _build_results(client, admin_auth, student_auth, exam_id, subject_id):
    topic_id = _topic(client, admin_auth, subject_id)
    first = create_published_question(
        client, admin_auth, exam_id, subject_id, "Two plus two?", topic_id=topic_id
    )
    second = create_published_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        "Capital of France?",
        topic_id=topic_id,
        difficulty="medium",
        options=[
            {"option_id": "A", "option_text": "Paris", "is_correct": True},
            {"option_id": "B", "option_text": "Rome", "is_correct": False},
        ],
    )
    created = create_test(
        client,
        admin_auth,
        exam_id,
        question_version_ids=[first["current_version_id"], second["current_version_id"]],
    )
    assert created.status_code == 201, created.text
    test_id = created.json()["id"]
    assert client.post(f"/api/v1/tests/{test_id}/publish", headers=admin_auth).status_code == 200

    _attempt(
        client,
        student_auth,
        test_id,
        [
            (first["current_version_id"], ["A"], 10),
            (second["current_version_id"], ["B"], 20),
        ],
    )
    _attempt(
        client,
        student_auth,
        test_id,
        [
            (first["current_version_id"], ["B"], 5),
            (second["current_version_id"], ["B"], 15),
        ],
    )
    return test_id, first, second


def test_student_analytics_aggregates(
    client, admin_auth, student_auth, exam_id, subject_id
):
    _build_results(client, admin_auth, student_auth, exam_id, subject_id)

    resp = client.get("/api/v1/analytics/me", headers=student_auth)
    assert resp.status_code == 200, resp.text
    data = resp.json()

    assert data["tests_taken"] == 2
    assert data["correct_count"] == 1
    assert data["incorrect_count"] == 3
    assert data["unanswered_count"] == 0
    assert data["accuracy"] == 25.0
    assert data["total_marks"] == 8.0
    assert data["marks_obtained"] == 0.5
    assert data["marks_percentage"] == 6.25
    assert data["repeated_mistakes"] == 1
    assert data["strongest_topic"] == "Algebra"
    assert data["weakest_topic"] == "Algebra"
    assert len(data["by_subject"]) == 1
    assert len(data["by_topic"]) == 1
    assert len(data["by_difficulty"]) == 2
    assert len(data["by_exam"]) == 1
    assert data["by_exam"][0]["tests"] == 1
    assert data["by_exam"][0]["results"] == 2
    assert len(data["trend"]) == 2
    assert data["trend"][0]["marks_obtained"] == 1.5
    assert data["trend"][1]["marks_obtained"] == -1.0
    assert data["total_time_seconds"] >= 0
    assert data["avg_response_time_seconds"] > 0


def test_analytics_access_control(
    client, admin_auth, student_auth, exam_id, subject_id
):
    _build_results(client, admin_auth, student_auth, exam_id, subject_id)
    me = client.get("/api/v1/auth/me", headers=student_auth).json()
    admin = client.get("/api/v1/auth/me", headers=admin_auth).json()

    allowed = client.get(
        f"/api/v1/analytics/students/{me['id']}", headers=student_auth
    )
    assert allowed.status_code == 200
    assert allowed.json()["student_id"] == me["id"]

    denied = client.get(
        f"/api/v1/analytics/students/{admin['id']}", headers=student_auth
    )
    assert denied.status_code == 404

    admin_view = client.get(
        f"/api/v1/analytics/students/{me['id']}", headers=admin_auth
    )
    assert admin_view.status_code == 200
    assert admin_view.json()["tests_taken"] == 2

    missing = client.get(
        "/api/v1/analytics/students/00000000-0000-0000-0000-000000000001",
        headers=admin_auth,
    )
    assert missing.status_code == 404


def test_admin_overview(client, admin_auth, student_auth, exam_id, subject_id):
    _build_results(client, admin_auth, student_auth, exam_id, subject_id)

    resp = client.get("/api/v1/analytics/overview", headers=admin_auth)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["students"] >= 1
    assert data["tests"] >= 1
    assert data["attempts"] == 2
    assert data["results"] == 2
    assert data["average_accuracy"] == 25.0
    assert data["average_marks_percentage"] == 6.25
    assert len(data["by_exam"]) == 1
    assert data["by_exam"][0]["results"] == 2
    assert len(data["recent_results"]) == 2
    assert data["recent_results"][0]["student_name"]

    forbidden = client.get("/api/v1/analytics/overview", headers=student_auth)
    assert forbidden.status_code == 403
