"""Question bank tests: creation, validation, immutability, visibility, versions."""
from tests.helpers import create_question, create_source


def test_create_question_with_options_and_version(client, admin_auth, exam_id, subject_id):
    resp = create_question(client, admin_auth, exam_id, subject_id)
    assert resp.status_code == 201, resp.text
    question = resp.json()
    assert question["status"] == "draft"
    assert question["current_version"]["version_number"] == 1
    assert question["current_version"]["approval_status"] == "draft"
    assert len(question["current_version"]["options"]) == 3
    assert question["current_version_id"] == question["current_version"]["id"]


def test_question_validation_errors(client, admin_auth, exam_id, subject_id):
    no_correct = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        options=[
            {"option_id": "A", "option_text": "4", "is_correct": False},
            {"option_id": "B", "option_text": "5", "is_correct": False},
        ],
    )
    assert no_correct.status_code == 409

    true_false_three = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        question_type="true_false",
    )
    assert true_false_three.status_code == 409

    missing_exam = create_question(
        client, admin_auth, "00000000-0000-0000-0000-000000000000", subject_id
    )
    assert missing_exam.status_code == 404

    other_subject = client.post(
        "/api/v1/subjects",
        json={"code": "HIST", "name": "History"},
        headers=admin_auth,
    ).json()
    topic = client.post(
        "/api/v1/topics",
        json={"subject_id": other_subject["id"], "name": "Ancient India"},
        headers=admin_auth,
    ).json()
    mismatched = create_question(
        client, admin_auth, exam_id, subject_id, topic_id=topic["id"]
    )
    assert mismatched.status_code == 409


def test_question_with_source_provenance(client, admin_auth, exam_id, subject_id):
    source = create_source(client, admin_auth).json()
    resp = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        sources=[
            {"source_id": source["id"], "page_section": "p. 12", "excerpt": "Indus"}
        ],
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["current_version"]["sources"][0]["source_id"] == source["id"]

    unknown = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        sources=[{"source_id": "00000000-0000-0000-0000-000000000000"}],
    )
    assert unknown.status_code == 404


def test_public_visibility_hides_answer_key(client, admin_auth, student_auth, exam_id, subject_id):
    draft = create_question(client, admin_auth, exam_id, subject_id).json()

    assert (
        client.get(f"/api/v1/questions/{draft['id']}", headers=student_auth).status_code
        == 404
    )
    listing = client.get("/api/v1/questions", headers=student_auth)
    assert listing.json() == []

    published = client.post(
        f"/api/v1/questions/{draft['id']}/publish", headers=admin_auth
    )
    assert published.status_code == 200, published.text
    assert published.json()["status"] == "published"

    listing = client.get("/api/v1/questions", headers=student_auth)
    assert listing.status_code == 200
    assert listing.headers["X-Total-Count"] == "1"
    public = listing.json()[0]
    assert "is_correct" not in public["options"][0]
    assert "explanation" not in public

    detail = client.get(f"/api/v1/questions/{draft['id']}", headers=student_auth)
    assert detail.status_code == 200
    assert "is_correct" not in detail.json()["options"][0]

    staff_view = client.get(f"/api/v1/questions/{draft['id']}", headers=admin_auth)
    assert staff_view.json()["current_version"]["options"][0]["is_correct"] is True


def test_manage_list_filters_and_pagination(client, admin_auth, exam_id, subject_id):
    for index in range(3):
        create_question(
            client, admin_auth, exam_id, subject_id, text=f"Question number {index}?"
        )
    manage = client.get("/api/v1/questions/manage?limit=2", headers=admin_auth)
    assert manage.status_code == 200
    assert len(manage.json()) == 2
    assert manage.headers["X-Total-Count"] == "3"

    drafts = client.get(
        "/api/v1/questions/manage?status=draft", headers=admin_auth
    )
    assert drafts.headers["X-Total-Count"] == "3"
    published = client.get(
        "/api/v1/questions/manage?status=published", headers=admin_auth
    )
    assert published.headers["X-Total-Count"] == "0"

    assert (
        client.get("/api/v1/questions/manage", headers=admin_auth).status_code == 200
    )


def test_draft_update_and_published_immutability(client, admin_auth, exam_id, subject_id):
    question = create_question(client, admin_auth, exam_id, subject_id).json()
    edited = client.patch(
        f"/api/v1/questions/{question['id']}",
        json={
            "question_text": "What is 3 + 3?",
            "options": [
                {"option_id": "A", "option_text": "6", "is_correct": True},
                {"option_id": "B", "option_text": "7", "is_correct": False},
            ],
        },
        headers=admin_auth,
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["current_version"]["question_text"] == "What is 3 + 3?"

    client.post(f"/api/v1/questions/{question['id']}/publish", headers=admin_auth)
    frozen = client.patch(
        f"/api/v1/questions/{question['id']}",
        json={"question_text": "Changed after publication"},
        headers=admin_auth,
    )
    assert frozen.status_code == 409

    new_version = client.post(
        f"/api/v1/questions/{question['id']}/versions",
        json={
            "question_text": "What is 3 + 3 (revised)?",
            "difficulty": "medium",
            "options": [
                {"option_id": "A", "option_text": "6", "is_correct": True},
                {"option_id": "B", "option_text": "8", "is_correct": False},
            ],
        },
        headers=admin_auth,
    )
    assert new_version.status_code == 201, new_version.text
    assert new_version.json()["version_number"] == 2

    versions = client.get(
        f"/api/v1/questions/{question['id']}/versions", headers=admin_auth
    )
    assert versions.headers["X-Total-Count"] == "2"
    assert versions.json()[0]["version_number"] == 2
    assert versions.json()[1]["is_current"] is False


def test_question_rbac(client, student_auth, exam_id, subject_id):
    assert (
        create_question(client, student_auth, exam_id, subject_id).status_code == 403
    )
    assert (
        client.get("/api/v1/questions/manage", headers=student_auth).status_code == 403
    )
