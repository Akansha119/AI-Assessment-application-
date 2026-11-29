"""Human review workflow tests: queue, decisions, history, RBAC."""
from tests.helpers import create_question


def _submitted(client, admin_auth, exam_id, subject_id, **kw):
    question = create_question(client, admin_auth, exam_id, subject_id, **kw).json()
    submit = client.post(
        f"/api/v1/questions/{question['id']}/submit", headers=admin_auth
    )
    assert submit.status_code == 200, submit.text
    return question, submit.json()["review_id"]


def test_approve_and_publish_flow(client, admin_auth, reviewer_auth, student_auth, exam_id, subject_id):
    question, review_id = _submitted(client, admin_auth, exam_id, subject_id)

    queue = client.get("/api/v1/question-reviews", headers=reviewer_auth)
    assert queue.status_code == 200, queue.text
    assert queue.headers["X-Total-Count"] == "1"
    entry = queue.json()[0]
    assert entry["id"] == review_id
    assert entry["question_id"] == question["id"]
    assert entry["version"]["question_text"].startswith("What is 2 + 2?")

    decision = client.post(
        f"/api/v1/question-reviews/{review_id}/decision",
        json={"decision": "approved", "notes": "Looks good", "publish": True},
        headers=reviewer_auth,
    )
    assert decision.status_code == 200, decision.text
    body = decision.json()
    assert body["decision"] == "approved"
    assert body["reviewed_at"] is not None
    assert body["version"]["approval_status"] == "approved"
    assert body["version"]["published_at"] is not None

    admin_view = client.get(f"/api/v1/questions/{question['id']}", headers=admin_auth)
    assert admin_view.json()["status"] == "published"

    student_list = client.get("/api/v1/questions", headers=student_auth)
    assert student_list.headers["X-Total-Count"] == "1"

    again = client.post(
        f"/api/v1/question-reviews/{review_id}/decision",
        json={"decision": "rejected"},
        headers=reviewer_auth,
    )
    assert again.status_code == 409

    history = client.get(
        f"/api/v1/question-reviews/{review_id}/history", headers=reviewer_auth
    )
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["decision"] == "approved"

    assert (
        client.get("/api/v1/question-reviews", headers=reviewer_auth).headers[
            "X-Total-Count"
        ]
        == "0"
    )


def test_reject_flow(client, admin_auth, reviewer_auth, exam_id, subject_id):
    question, review_id = _submitted(client, admin_auth, exam_id, subject_id)
    decision = client.post(
        f"/api/v1/question-reviews/{review_id}/decision",
        json={"decision": "rejected", "notes": "Incorrect answer key"},
        headers=reviewer_auth,
    )
    assert decision.status_code == 200
    assert decision.json()["version"]["approval_status"] == "rejected"

    admin_view = client.get(f"/api/v1/questions/{question['id']}", headers=admin_auth)
    assert admin_view.json()["status"] == "rejected"

    frozen = client.patch(
        f"/api/v1/questions/{question['id']}",
        json={"question_text": "Edited rejected question"},
        headers=admin_auth,
    )
    assert frozen.status_code == 409


def test_changes_requested_then_resubmit(client, admin_auth, reviewer_auth, exam_id, subject_id):
    question, review_id = _submitted(client, admin_auth, exam_id, subject_id)
    decision = client.post(
        f"/api/v1/question-reviews/{review_id}/decision",
        json={"decision": "changes_requested", "notes": "Clarify wording"},
        headers=reviewer_auth,
    )
    assert decision.status_code == 200
    assert decision.json()["version"]["approval_status"] == "changes_requested"

    edited = client.patch(
        f"/api/v1/questions/{question['id']}",
        json={"question_text": "What is 2 + 2 when both are integers?"},
        headers=admin_auth,
    )
    assert edited.status_code == 200, edited.text

    resubmitted = client.post(
        f"/api/v1/questions/{question['id']}/submit", headers=admin_auth
    )
    assert resubmitted.status_code == 200
    assert resubmitted.json()["review_id"] != review_id

    queue = client.get(
        "/api/v1/question-reviews?decision=pending", headers=reviewer_auth
    )
    assert queue.headers["X-Total-Count"] == "1"

    history = client.get(
        f"/api/v1/question-reviews/{review_id}/history", headers=reviewer_auth
    )
    assert len(history.json()) == 2
    assert [item["decision"] for item in history.json()] == [
        "changes_requested",
        "pending",
    ]


def test_review_queue_filters_by_exam(client, admin_auth, reviewer_auth, exam_id, subject_id):
    other_exam = client.post(
        "/api/v1/exams",
        json={"code": "OTHER", "name": "Other"},
        headers=admin_auth,
    ).json()
    _submitted(client, admin_auth, exam_id, subject_id)
    _submitted(client, admin_auth, other_exam["id"], subject_id)

    scoped = client.get(
        f"/api/v1/question-reviews?exam_id={exam_id}", headers=reviewer_auth
    )
    assert scoped.headers["X-Total-Count"] == "1"
    assert scoped.json()[0]["exam_id"] == exam_id


def test_review_rbac(client, admin_auth, student_auth, exam_id, subject_id):
    _, review_id = _submitted(client, admin_auth, exam_id, subject_id)
    assert (
        client.get("/api/v1/question-reviews", headers=student_auth).status_code == 403
    )
    assert (
        client.post(
            f"/api/v1/question-reviews/{review_id}/decision",
            json={"decision": "approved"},
            headers=student_auth,
        ).status_code
        == 403
    )
