"""Exam-subject mapping API tests (Phase 2)."""


def test_map_subject_to_exam(client, admin_auth, exam_id, subject_id):
    resp = client.post(
        "/api/v1/exam-subjects",
        json={"exam_id": exam_id, "subject_id": subject_id, "weightage": 50},
        headers=admin_auth,
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert float(body["weightage"]) == 50
    assert body["subject"]["code"] == "CS"


def test_map_subject_student_forbidden(client, student_auth, exam_id, subject_id):
    resp = client.post(
        "/api/v1/exam-subjects",
        json={"exam_id": exam_id, "subject_id": subject_id},
        headers=student_auth,
    )
    assert resp.status_code == 403, resp.text


def test_duplicate_mapping_conflict(client, admin_auth, exam_id, subject_id):
    payload = {"exam_id": exam_id, "subject_id": subject_id}
    first = client.post("/api/v1/exam-subjects", json=payload, headers=admin_auth)
    assert first.status_code == 201, first.text
    second = client.post("/api/v1/exam-subjects", json=payload, headers=admin_auth)
    assert second.status_code == 409, second.text


def test_mapping_unknown_subject_404(client, admin_auth, exam_id):
    resp = client.post(
        "/api/v1/exam-subjects",
        json={
            "exam_id": exam_id,
            "subject_id": "00000000-0000-0000-0000-000000000002",
        },
        headers=admin_auth,
    )
    assert resp.status_code == 404, resp.text


def test_list_update_delete_mapping(client, admin_auth, exam_id, subject_id):
    created = client.post(
        "/api/v1/exam-subjects",
        json={"exam_id": exam_id, "subject_id": subject_id, "weightage": 30},
        headers=admin_auth,
    )
    mapping_id = created.json()["id"]

    listed = client.get(f"/api/v1/exam-subjects?exam_id={exam_id}", headers=admin_auth)
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 1

    updated = client.patch(
        f"/api/v1/exam-subjects/{mapping_id}",
        json={"weightage": 70},
        headers=admin_auth,
    )
    assert updated.status_code == 200, updated.text
    assert float(updated.json()["weightage"]) == 70

    deleted = client.delete(
        f"/api/v1/exam-subjects/{mapping_id}", headers=admin_auth
    )
    assert deleted.status_code == 204, deleted.text

    after = client.get(f"/api/v1/exam-subjects?exam_id={exam_id}", headers=admin_auth)
    assert after.json() == []
