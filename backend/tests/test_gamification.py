"""Phase 7 gamification: badges, streaks, leaderboards and admin rules."""
from tests.helpers import create_published_question, create_test

PASSWORD = "ManagedPass123"


def _attempt(client, headers, test_id, answers):
    started = client.post(f"/api/v1/attempts?test_id={test_id}", headers=headers)
    assert started.status_code == 201, started.text
    attempt = started.json()
    by_version = {item["question_version_id"]: item for item in attempt["questions"]}
    for version_id, selected in answers:
        assert version_id in by_version
        saved = client.post(
            f"/api/v1/attempts/{attempt['id']}/answers",
            json={
                "question_version_id": version_id,
                "selected_option_ids": selected,
                "time_spent_seconds": 5,
            },
            headers=headers,
        )
        assert saved.status_code == 200, saved.text
    submitted = client.post(
        f"/api/v1/attempts/{attempt['id']}/submit", headers=headers
    )
    assert submitted.status_code == 200, submitted.text
    return submitted.json()


def _two_question_test(client, admin_auth, exam_id, subject_id):
    first = create_published_question(
        client, admin_auth, exam_id, subject_id, "Two plus two?"
    )
    second = create_published_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        "Capital of France?",
        options=[
            {"option_id": "A", "option_text": "Paris", "is_correct": True},
            {"option_id": "B", "option_text": "Rome", "is_correct": False},
        ],
    )
    created = create_test(
        client,
        admin_auth,
        exam_id,
        question_version_ids=[
            first["current_version_id"],
            second["current_version_id"],
        ],
    )
    assert created.status_code == 201, created.text
    test_id = created.json()["id"]
    published = client.post(
        f"/api/v1/tests/{test_id}/publish", headers=admin_auth
    )
    assert published.status_code == 200, published.text
    return test_id, first["current_version_id"], second["current_version_id"]


def _create_student(client, admin_auth, email, alias):
    created = client.post(
        "/api/v1/users",
        json={
            "email": email,
            "password": PASSWORD,
            "display_alias": alias,
            "role": "student",
        },
        headers=admin_auth,
    )
    assert created.status_code == 201, created.text
    login = client.post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_first_result_awards_badges_and_starts_streak(
    client, admin_auth, student_auth, exam_id, subject_id
):
    test_id, first_version, second_version = _two_question_test(
        client, admin_auth, exam_id, subject_id
    )
    _attempt(
        client,
        student_auth,
        test_id,
        [(first_version, ["A"]), (second_version, ["A"])],
    )

    streak = client.get("/api/v1/gamification/streaks", headers=student_auth)
    assert streak.status_code == 200, streak.text
    body = streak.json()
    assert body["current_streak"] == 1
    assert body["longest_streak"] == 1
    assert body["total_practice_days"] == 1

    awarded = client.get("/api/v1/gamification/badges/awarded", headers=student_auth)
    assert awarded.status_code == 200, awarded.text
    codes = {item["badge"]["code"] for item in awarded.json()}
    assert "first_steps" in codes
    assert "perfect_score" in codes

    badges = client.get("/api/v1/gamification/badges", headers=student_auth)
    assert badges.status_code == 200, badges.text
    statuses = {item["code"]: item["awarded"] for item in badges.json()}
    assert statuses["first_steps"] is True
    assert statuses["getting_going"] is False

    summary = client.get("/api/v1/gamification/summary", headers=student_auth)
    assert summary.status_code == 200, summary.text
    assert summary.json()["streak"]["current_streak"] == 1
    assert len(summary.json()["awards"]) >= 2


def test_improvement_accuracy_and_recompute(
    client, admin_auth, student_auth, exam_id, subject_id
):
    test_id, first_version, second_version = _two_question_test(
        client, admin_auth, exam_id, subject_id
    )
    _attempt(
        client,
        student_auth,
        test_id,
        [(first_version, ["A"]), (second_version, ["B"])],
    )
    _attempt(
        client,
        student_auth,
        test_id,
        [(first_version, ["A"]), (second_version, ["A"])],
    )
    _attempt(
        client,
        student_auth,
        test_id,
        [(first_version, ["A"]), (second_version, ["A"])],
    )

    awarded = client.get("/api/v1/gamification/badges/awarded", headers=student_auth)
    codes = {item["badge"]["code"] for item in awarded.json()}
    assert "improver_10" in codes
    assert "accuracy_70" in codes
    assert "getting_going" not in codes

    recompute = client.post("/api/v1/gamification/recompute", headers=admin_auth)
    assert recompute.status_code == 200, recompute.text
    assert recompute.json()["students_processed"] >= 1
    assert recompute.json()["awards_granted"] == 0

    forbidden = client.post("/api/v1/gamification/recompute", headers=student_auth)
    assert forbidden.status_code == 403


def test_leaderboards_and_admin_badge_rules(
    client, admin_auth, student_auth, exam_id, subject_id
):
    test_id, first_version, _ = _two_question_test(
        client, admin_auth, exam_id, subject_id
    )
    _attempt(client, student_auth, test_id, [(first_version, ["A"])])
    second_auth = _create_student(
        client, admin_auth, "second.leader@example.com", "Second Learner"
    )
    _attempt(client, second_auth, test_id, [(first_version, ["B"])])

    board = client.get(
        f"/api/v1/gamification/leaderboards?exam_id={exam_id}&category=overall",
        headers=student_auth,
    )
    assert board.status_code == 200, board.text
    entries = board.json()["entries"]
    assert entries[0]["display_alias"] == "phase2-student"
    assert entries[0]["marks_percentage"] == 50.0
    assert entries[1]["display_alias"] == "Second Learner"
    assert all("@" not in entry["display_alias"] for entry in entries)

    accuracy = client.get(
        f"/api/v1/gamification/leaderboards?exam_id={exam_id}&category=accuracy",
        headers=student_auth,
    )
    assert accuracy.status_code == 200, accuracy.text
    assert accuracy.json()["entries"][0]["accuracy"] == 100.0

    missing = client.get(
        f"/api/v1/gamification/leaderboards?exam_id={exam_id}",
        headers=student_auth,
    )
    assert missing.status_code == 200

    invalid_exam = client.get(
        "/api/v1/gamification/leaderboards?exam_id=00000000-0000-0000-0000-000000000000",
        headers=student_auth,
    )
    assert invalid_exam.status_code == 404

    payload = {
        "code": "custom_reader",
        "name": "Custom Reader",
        "description": "Read five source documents.",
        "category": "special",
        "criteria_type": "tests_completed",
        "threshold": 2,
    }
    created = client.post(
        "/api/v1/gamification/badges", json=payload, headers=admin_auth
    )
    assert created.status_code == 201, created.text
    badge_id = created.json()["id"]
    duplicate = client.post(
        "/api/v1/gamification/badges", json=payload, headers=admin_auth
    )
    assert duplicate.status_code == 409
    student_forbidden = client.post(
        "/api/v1/gamification/badges", json={**payload, "code": "student_badge"},
        headers=student_auth,
    )
    assert student_forbidden.status_code == 403

    updated = client.patch(
        f"/api/v1/gamification/badges/{badge_id}",
        json={"threshold": 3, "is_active": False},
        headers=admin_auth,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["threshold"] == 3.0
    assert updated.json()["is_active"] is False

    deleted = client.delete(
        f"/api/v1/gamification/badges/{badge_id}", headers=admin_auth
    )
    assert deleted.status_code == 204
    missing_badge = client.patch(
        f"/api/v1/gamification/badges/{badge_id}",
        json={"threshold": 4},
        headers=admin_auth,
    )
    assert missing_badge.status_code == 404
