"""Phase 6 AI integration: RAG generation, tutor chat and access control."""
import uuid

from tests.helpers import create_source


SOURCE_TEXT = (
    "Algebra is a branch of mathematics that studies symbols and the rules for "
    "manipulating them. In elementary algebra, letters represent numbers in "
    "equations and formulas. Solving a linear equation means finding the value "
    "of the unknown variable that makes the equation true.\n\n"
    "The quadratic formula gives the solutions of a quadratic equation. "
    "Geometry studies shapes, sizes and the properties of space."
)


def _upload_source(client, admin_auth, title="Algebra Notes"):
    created = create_source(client, admin_auth, title=title)
    assert created.status_code == 201, created.text
    source_id = created.json()["id"]
    uploaded = client.post(
        f"/api/v1/sources/{source_id}/documents",
        files={"file": ("algebra.txt", SOURCE_TEXT, "text/plain")},
        data={"version_label": "v1"},
        headers=admin_auth,
    )
    assert uploaded.status_code == 201, uploaded.text
    chunks = client.get(f"/api/v1/sources/{source_id}/chunks", headers=admin_auth)
    assert chunks.status_code == 200, chunks.text
    assert chunks.json(), "source upload should index chunks"
    return source_id


def _topic(client, headers, subject_id, name="Algebra"):
    response = client.post(
        "/api/v1/topics", json={"subject_id": subject_id, "name": name}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_generate_questions_creates_grounded_drafts(
    client, admin_auth, student_auth, exam_id, subject_id
):
    source_id = _upload_source(client, admin_auth)
    topic_id = _topic(client, admin_auth, subject_id)

    response = client.post(
        "/api/v1/ai/generate-questions",
        json={
            "exam_id": exam_id,
            "subject_id": subject_id,
            "topic_id": topic_id,
            "count": 2,
            "difficulty": "easy",
            "source_ids": [source_id],
            "instructions": "Focus on linear equations.",
        },
        headers=admin_auth,
    )
    assert response.status_code == 201, response.text
    job = response.json()
    assert job["status"] == "completed", job
    assert job["provider"] == "mock"
    assert job["count_generated"] >= 1
    assert len(job["questions"]) == job["count_generated"]
    for question in job["questions"]:
        assert question["status"] == "draft"
        assert question["category"] == "ai_generated"
        version = question["current_version"]
        assert version["approval_status"] == "draft"
        assert version["sources"], "generated question must cite a source chunk"
        assert version["sources"][0]["source_id"] == source_id
        assert sum(option["is_correct"] for option in version["options"]) == 1

    listed = client.get("/api/v1/ai/generation-jobs", headers=admin_auth)
    assert listed.status_code == 200, listed.text
    assert listed.json()[0]["id"] == job["id"]

    usage = client.get("/api/v1/ai/usage", headers=admin_auth)
    assert usage.status_code == 200, usage.text
    assert usage.json()["drafts_generated"] == job["count_generated"]

    forbidden = client.post(
        "/api/v1/ai/generate-questions",
        json={"exam_id": exam_id, "subject_id": subject_id, "count": 1},
        headers=student_auth,
    )
    assert forbidden.status_code == 403


def test_generation_validation_and_missing_sources(
    client, admin_auth, exam_id, subject_id
):
    bad_topic = client.post(
        "/api/v1/ai/generate-questions",
        json={
            "exam_id": exam_id,
            "subject_id": subject_id,
            "topic_id": str(uuid.uuid4()),
            "count": 1,
        },
        headers=admin_auth,
    )
    assert bad_topic.status_code == 404

    missing_source = client.post(
        "/api/v1/ai/generate-questions",
        json={
            "exam_id": exam_id,
            "subject_id": subject_id,
            "count": 1,
            "source_ids": [str(uuid.uuid4())],
        },
        headers=admin_auth,
    )
    assert missing_source.status_code == 404


def test_tutor_chat_is_grounded_and_persisted(
    client, admin_auth, student_auth, exam_id, subject_id
):
    _upload_source(client, admin_auth, title="Tutor Algebra")

    response = client.post(
        "/api/v1/ai/chat",
        json={"message": "Explain linear equations using the source."},
        headers=student_auth,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["reply"]
    assert body["provider"] == "mock"
    assert body["citations"], "matching source should produce citations"
    conversation_id = body["conversation_id"]

    detail = client.get(
        f"/api/v1/ai/conversations/{conversation_id}", headers=student_auth
    )
    assert detail.status_code == 200, detail.text
    messages = detail.json()["messages"]
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[1]["citations"]

    follow_up = client.post(
        "/api/v1/ai/chat",
        json={
            "message": "What is my recorded accuracy?",
            "conversation_id": conversation_id,
        },
        headers=student_auth,
    )
    assert follow_up.status_code == 200, follow_up.text
    assert "Accuracy" in follow_up.json()["reply"]

    conversations = client.get("/api/v1/ai/conversations", headers=student_auth)
    assert conversations.status_code == 200, conversations.text
    assert conversations.json()[0]["id"] == conversation_id

    other = client.get(
        f"/api/v1/ai/conversations/{uuid.uuid4()}", headers=student_auth
    )
    assert other.status_code == 404

    deleted = client.delete(
        f"/api/v1/ai/conversations/{conversation_id}", headers=student_auth
    )
    assert deleted.status_code == 204
    gone = client.get(
        f"/api/v1/ai/conversations/{conversation_id}", headers=student_auth
    )
    assert gone.status_code == 404
