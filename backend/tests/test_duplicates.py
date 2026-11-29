"""Duplicate detection tests: exact, normalized, trigram, semantic, scoping."""
from tests.helpers import create_question


def _publish(client, headers, question_id):
    resp = client.post(f"/api/v1/questions/{question_id}/publish", headers=headers)
    assert resp.status_code == 200, resp.text


def test_exact_and_normalized_duplicates(client, admin_auth, exam_id, subject_id):
    original = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        text="Which river flows through the city of Varanasi?",
    ).json()
    _publish(client, admin_auth, original["id"])

    candidate = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        text="which river flows through the city of varanasi",
    ).json()

    check = client.post(
        f"/api/v1/questions/{candidate['id']}/duplicate-check",
        json={},
        headers=admin_auth,
    )
    assert check.status_code == 200, check.text
    matches = check.json()["matches"]
    assert len(matches) == 1
    match = matches[0]
    assert match["question_id"] == original["id"]
    assert match["normalized"] is True
    assert match["score"] == 1.0
    assert match["method"] == "normalized"


def test_similar_but_not_identical_matches(client, admin_auth, exam_id, subject_id):
    original = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        text="Which river flows through the city of Varanasi in Uttar Pradesh?",
    ).json()
    _publish(client, admin_auth, original["id"])

    candidate = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        text="Which river flows through Varanasi in Uttar Pradesh?",
    ).json()

    check = client.post(
        f"/api/v1/questions/{candidate['id']}/duplicate-check",
        json={"threshold": 0.3},
        headers=admin_auth,
    )
    matches = check.json()["matches"]
    assert matches, check.text
    assert matches[0]["exact"] is False
    assert matches[0]["normalized"] is False
    assert matches[0]["score"] >= 0.3
    assert matches[0]["method"] in {"trigram", "semantic"}


def test_unrelated_text_has_no_matches(client, admin_auth, exam_id, subject_id):
    original = create_question(
        client, admin_auth, exam_id, subject_id, text="Which river flows through Varanasi?"
    ).json()
    _publish(client, admin_auth, original["id"])
    candidate = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        text="Who wrote the play Hamlet?",
    ).json()
    check = client.post(
        f"/api/v1/questions/{candidate['id']}/duplicate-check",
        json={"threshold": 0.8},
        headers=admin_auth,
    )
    assert check.json()["matches"] == []


def test_duplicate_detection_scoped_to_exam(client, admin_auth, exam_id, subject_id):
    other_exam = client.post(
        "/api/v1/exams",
        json={"code": "SSC", "name": "Staff Selection"},
        headers=admin_auth,
    ).json()
    create_question(
        client,
        admin_auth,
        other_exam["id"],
        subject_id,
        text="Which river flows through Varanasi?",
    )

    precheck = client.post(
        f"/api/v1/questions/duplicate-check?exam_id={exam_id}",
        json={"question_text": "Which river flows through Varanasi?"},
        headers=admin_auth,
    )
    assert precheck.status_code == 200, precheck.text
    assert precheck.json()["matches"] == []


def test_precreate_duplicate_check_and_self_exclusion(client, admin_auth, exam_id, subject_id):
    original = create_question(
        client,
        admin_auth,
        exam_id,
        subject_id,
        text="What is the capital of Australia?",
    ).json()

    precheck = client.post(
        f"/api/v1/questions/duplicate-check?exam_id={exam_id}",
        json={"question_text": "What is the capital of Australia?", "threshold": 0.5},
        headers=admin_auth,
    )
    assert precheck.status_code == 200
    assert len(precheck.json()["matches"]) == 1
    assert precheck.json()["matches"][0]["exact"] is True

    self_check = client.post(
        f"/api/v1/questions/{original['id']}/duplicate-check",
        json={},
        headers=admin_auth,
    )
    assert self_check.status_code == 200
    assert self_check.json()["matches"] == []

    missing_text = client.post(
        f"/api/v1/questions/duplicate-check?exam_id={exam_id}",
        json={},
        headers=admin_auth,
    )
    assert missing_text.status_code == 422
