"""Phase 4 assessment engine tests."""
import uuid
from datetime import datetime, timedelta, timezone

from app.models.assessment import TestAttempt
from tests.helpers import create_published_question, create_test


def _topic(client, headers, subject_id, name="Algebra"):
    resp = client.post(
        "/api/v1/topics", json={"subject_id": subject_id, "name": name}, headers=headers
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _three_questions(client, admin_auth, exam_id, subject_id, topic_id):
    easy = create_published_question(
        client, admin_auth, exam_id, subject_id, "Easy question?", topic_id=topic_id
    )
    medium = create_published_question(
        client, admin_auth, exam_id, subject_id, "Medium question?",
        topic_id=topic_id, difficulty="medium",
        options=[
            {"option_id": "A", "option_text": "Wrong", "is_correct": False},
            {"option_id": "B", "option_text": "Right", "is_correct": True},
            {"option_id": "C", "option_text": "Wrong 2", "is_correct": False},
        ],
    )
    hard = create_published_question(
        client, admin_auth, exam_id, subject_id, "Hard question?",
        topic_id=topic_id, difficulty="hard",
        options=[
            {"option_id": "A", "option_text": "Wrong", "is_correct": False},
            {"option_id": "B", "option_text": "Wrong 2", "is_correct": False},
            {"option_id": "C", "option_text": "Right", "is_correct": True},
        ],
    )
    return easy, medium, hard


def _start(client, headers, test_id):
    resp = client.post(f"/api/v1/attempts?test_id={test_id}", headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_create_test_visibility_and_publish(
    client, admin_auth, student_auth, exam_id, subject_id
):
    q1 = create_published_question(client, admin_auth, exam_id, subject_id, "Question one?")
    q2 = create_published_question(client, admin_auth, exam_id, subject_id, "Question two?")
    created = create_test(
        client, admin_auth, exam_id,
        question_version_ids=[q1["current_version_id"], q2["current_version_id"]],
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "draft"
    assert body["question_count"] == 2
    assert body["total_marks"] == 4.0

    assert client.get("/api/v1/tests", headers=student_auth).json() == []
    assert client.get(f"/api/v1/tests/{body['id']}", headers=student_auth).status_code == 404

    published = client.post(
        f"/api/v1/tests/{body['id']}/publish", headers=admin_auth
    )
    assert published.status_code == 200, published.text

    listed = client.get("/api/v1/tests", headers=student_auth)
    assert listed.status_code == 200
    assert listed.headers["X-Total-Count"] == "1"
    assert listed.json()[0]["id"] == body["id"]

    detail = client.get(f"/api/v1/tests/{body['id']}", headers=student_auth)
    assert detail.status_code == 200
    questions = detail.json()["questions"]
    assert len(questions) == 2
    assert "is_correct" not in questions[0]["options"][0]
    assert "explanation" not in questions[0]


def test_test_requires_published_questions(
    client, admin_auth, exam_id, subject_id
):
    draft = client.post(
        "/api/v1/questions",
        json={
            "exam_id": exam_id,
            "subject_id": subject_id,
            "question_type": "mcq_single",
            "question_text": "Unapproved?",
            "difficulty": "easy",
            "options": [
                {"option_id": "A", "option_text": "Yes", "is_correct": True},
                {"option_id": "B", "option_text": "No", "is_correct": False},
            ],
        },
        headers=admin_auth,
    )
    assert draft.status_code == 201, draft.text
    version_id = draft.json()["current_version_id"]

    explicit = create_test(
        client, admin_auth, exam_id, question_version_ids=[version_id]
    )
    assert explicit.status_code == 409
    assert "published" in explicit.json()["detail"].lower()

    auto = create_test(client, admin_auth, exam_id, count=1)
    assert auto.status_code == 409


def test_attempt_scoring_and_results(
    client, admin_auth, student_auth, exam_id, subject_id
):
    topic_id = _topic(client, admin_auth, subject_id)
    easy, medium, hard = _three_questions(
        client, admin_auth, exam_id, subject_id, topic_id
    )
    created = create_test(
        client, admin_auth, exam_id,
        question_version_ids=[
            easy["current_version_id"],
            medium["current_version_id"],
            hard["current_version_id"],
        ],
    )
    assert created.status_code == 201, created.text
    test_id = created.json()["id"]
    client.post(f"/api/v1/tests/{test_id}/publish", headers=admin_auth)

    attempt = _start(client, student_auth, test_id)
    assert attempt["status"] == "in_progress"
    assert attempt["remaining_seconds"] > 0
    assert len(attempt["questions"]) == 3
    assert "is_correct" not in attempt["questions"][0]["options"][0]

    def answer(version_id, selected, spent):
        resp = client.post(
            f"/api/v1/attempts/{attempt['id']}/answers",
            json={
                "question_version_id": version_id,
                "selected_option_ids": selected,
                "time_spent_seconds": spent,
            },
            headers=student_auth,
        )
        assert resp.status_code == 200, resp.text

    answer(easy["current_version_id"], ["A"], 10)
    answer(medium["current_version_id"], ["A"], 20)

    submitted = client.post(
        f"/api/v1/attempts/{attempt['id']}/submit", headers=student_auth
    )
    assert submitted.status_code == 200, submitted.text
    result = submitted.json()
    assert result["total_marks"] == 6.0
    assert result["marks_obtained"] == 1.5
    assert result["marks_percentage"] == 25.0
    assert result["correct_count"] == 1
    assert result["incorrect_count"] == 1
    assert result["unanswered_count"] == 1
    assert result["accuracy"] == 50.0
    assert result["avg_response_time_seconds"] == 15.0

    again = client.post(
        f"/api/v1/attempts/{attempt['id']}/submit", headers=student_auth
    )
    assert again.status_code == 200
    assert again.json()["id"] == result["id"]

    detail = client.get(f"/api/v1/results/{result['id']}", headers=student_auth)
    assert detail.status_code == 200
    detail_body = detail.json()
    assert len(detail_body["questions"]) == 3
    assert detail_body["questions"][0]["explanation"] == "Basic arithmetic."
    assert detail_body["questions"][0]["is_correct"] is True
    assert detail_body["questions"][2]["is_correct"] is None

    analytics = client.get(
        f"/api/v1/results/{result['id']}/analytics", headers=student_auth
    )
    assert analytics.status_code == 200
    analytics_body = analytics.json()
    assert len(analytics_body["by_difficulty"]) == 3
    assert len(analytics_body["by_topic"]) == 1
    topic_stats = analytics_body["by_topic"][0]
    assert topic_stats["total"] == 3
    assert topic_stats["correct"] == 1
    assert topic_stats["accuracy"] == 50.0

    history = client.get("/api/v1/results", headers=student_auth)
    assert history.status_code == 200
    assert history.headers["X-Total-Count"] == "1"
    assert history.json()[0]["id"] == result["id"]


def test_autosave_review_flag_and_validation(
    client, admin_auth, student_auth, exam_id, subject_id
):
    question = create_published_question(
        client, admin_auth, exam_id, subject_id, "Autosave?"
    )
    created = create_test(
        client, admin_auth, exam_id,
        question_version_ids=[question["current_version_id"]],
    )
    test_id = created.json()["id"]
    client.post(f"/api/v1/tests/{test_id}/publish", headers=admin_auth)
    attempt = _start(client, student_auth, test_id)
    version_id = attempt["questions"][0]["question_version_id"]

    first = client.post(
        f"/api/v1/attempts/{attempt['id']}/answers",
        json={"question_version_id": version_id, "selected_option_ids": [], "time_spent_seconds": 5},
        headers=student_auth,
    )
    assert first.status_code == 200
    assert first.json()["selected_option_ids"] == []

    second = client.post(
        f"/api/v1/attempts/{attempt['id']}/answers",
        json={"question_version_id": version_id, "selected_option_ids": ["A"], "time_spent_seconds": 7},
        headers=student_auth,
    )
    assert second.status_code == 200
    assert second.json()["selected_option_ids"] == ["A"]
    assert second.json()["time_spent_seconds"] == 12

    flagged = client.patch(
        f"/api/v1/attempts/{attempt['id']}/review-flag",
        json={"question_version_id": version_id, "is_marked_for_review": True},
        headers=student_auth,
    )
    assert flagged.status_code == 200
    assert flagged.json()["is_marked_for_review"] is True

    state = client.get(f"/api/v1/attempts/{attempt['id']}", headers=student_auth)
    assert state.status_code == 200
    assert state.json()["questions"][0]["selected_option_ids"] == ["A"]
    assert state.json()["questions"][0]["is_marked_for_review"] is True

    invalid = client.post(
        f"/api/v1/attempts/{attempt['id']}/answers",
        json={"question_version_id": version_id, "selected_option_ids": ["Z"]},
        headers=student_auth,
    )
    assert invalid.status_code == 409

    missing = client.post(
        f"/api/v1/attempts/{attempt['id']}/answers",
        json={
            "question_version_id": "00000000-0000-0000-0000-000000000001",
            "selected_option_ids": ["A"],
        },
        headers=student_auth,
    )
    assert missing.status_code == 404


def test_timer_auto_submit(
    client, db_session, admin_auth, student_auth, exam_id, subject_id
):
    question = create_published_question(
        client, admin_auth, exam_id, subject_id, "Timed question?"
    )
    created = create_test(
        client, admin_auth, exam_id,
        question_version_ids=[question["current_version_id"]],
    )
    test_id = created.json()["id"]
    client.post(f"/api/v1/tests/{test_id}/publish", headers=admin_auth)
    attempt = _start(client, student_auth, test_id)

    row = db_session.get(TestAttempt, uuid.UUID(attempt["id"]))
    row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()

    state = client.get(f"/api/v1/attempts/{attempt['id']}", headers=student_auth)
    assert state.status_code == 200
    assert state.json()["status"] == "expired"
    assert state.json()["result"] is not None
    assert state.json()["remaining_seconds"] == 0

    late = client.post(
        f"/api/v1/attempts/{attempt['id']}/answers",
        json={
            "question_version_id": attempt["questions"][0]["question_version_id"],
            "selected_option_ids": ["A"],
        },
        headers=student_auth,
    )
    assert late.status_code == 409

    submit = client.post(
        f"/api/v1/attempts/{attempt['id']}/submit", headers=student_auth
    )
    assert submit.status_code == 200
    assert submit.json()["status"] == "expired"


def test_attempt_ownership_and_single_active(
    client, admin_auth, student_auth, reviewer_auth, exam_id, subject_id
):
    question = create_published_question(
        client, admin_auth, exam_id, subject_id, "Owned question?"
    )
    created = create_test(
        client, admin_auth, exam_id,
        question_version_ids=[question["current_version_id"]],
    )
    test_id = created.json()["id"]
    client.post(f"/api/v1/tests/{test_id}/publish", headers=admin_auth)
    attempt = _start(client, student_auth, test_id)

    duplicate = client.post(
        f"/api/v1/attempts?test_id={test_id}", headers=student_auth
    )
    assert duplicate.status_code == 409

    assert client.get(
        f"/api/v1/attempts/{attempt['id']}", headers=reviewer_auth
    ).status_code == 404
    assert client.get(
        f"/api/v1/attempts/{attempt['id']}", headers=admin_auth
    ).status_code == 200

    submitted = client.post(
        f"/api/v1/attempts/{attempt['id']}/submit", headers=student_auth
    )
    result_id = submitted.json()["id"]
    assert client.get(
        f"/api/v1/results/{result_id}", headers=reviewer_auth
    ).status_code == 404
    assert client.get(
        f"/api/v1/results/{result_id}", headers=admin_auth
    ).status_code == 200


def test_published_test_is_immutable_and_retirable(
    client, admin_auth, student_auth, exam_id, subject_id
):
    question = create_published_question(
        client, admin_auth, exam_id, subject_id, "Retire question?"
    )
    created = create_test(
        client, admin_auth, exam_id,
        question_version_ids=[question["current_version_id"]],
    )
    test_id = created.json()["id"]
    client.post(f"/api/v1/tests/{test_id}/publish", headers=admin_auth)

    edited = client.patch(
        f"/api/v1/tests/{test_id}", json={"title": "Changed"}, headers=admin_auth
    )
    assert edited.status_code == 409

    retired = client.post(f"/api/v1/tests/{test_id}/retire", headers=admin_auth)
    assert retired.status_code == 200
    assert retired.json()["status"] == "retired"

    assert client.get("/api/v1/tests", headers=student_auth).json() == []
    assert client.post(
        f"/api/v1/attempts?test_id={test_id}", headers=student_auth
    ).status_code == 404
