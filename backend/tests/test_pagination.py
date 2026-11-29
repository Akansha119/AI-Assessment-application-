"""Pagination contract tests: skip/limit slicing plus X-Total-Count header."""


def _create_subjects(client, headers, count: int):
    for index in range(count):
        resp = client.post(
            "/api/v1/subjects",
            json={"code": f"PAG-{index}", "name": f"Subject {index}"},
            headers=headers,
        )
        assert resp.status_code == 201, resp.text


def test_subject_pagination_and_total_header(client, admin_auth):
    _create_subjects(client, admin_auth, 5)

    first = client.get("/api/v1/subjects?skip=0&limit=2", headers=admin_auth)
    assert first.status_code == 200, first.text
    assert len(first.json()) == 2
    assert first.headers["X-Total-Count"] == "5"

    last = client.get("/api/v1/subjects?skip=4&limit=2", headers=admin_auth)
    assert len(last.json()) == 1
    assert last.headers["X-Total-Count"] == "5"

    beyond = client.get("/api/v1/subjects?skip=50&limit=2", headers=admin_auth)
    assert beyond.json() == []
    assert beyond.headers["X-Total-Count"] == "5"


def test_exam_pagination_total_reflects_all_rows(client, admin_auth):
    for index in range(3):
        resp = client.post(
            "/api/v1/exams",
            json={"code": f"PAGX-{index}", "name": f"Exam {index}"},
            headers=admin_auth,
        )
        assert resp.status_code == 201, resp.text

    resp = client.get("/api/v1/exams?limit=1", headers=admin_auth)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.headers["X-Total-Count"] == "3"


def test_pattern_and_mapping_totals_are_scoped_to_exam(
    client, admin_auth, exam_id, subject_id
):
    other_exam = client.post(
        "/api/v1/exams",
        json={"code": "PAG-OTHER", "name": "Other exam"},
        headers=admin_auth,
    ).json()

    for name in ("A", "B"):
        assert (
            client.post(
                "/api/v1/exam-patterns",
                json={"exam_id": exam_id, "name": name},
                headers=admin_auth,
            ).status_code
            == 201
        )
    assert (
        client.post(
            "/api/v1/exam-patterns",
            json={"exam_id": other_exam["id"], "name": "C"},
            headers=admin_auth,
        ).status_code
        == 201
    )

    scoped = client.get(
        f"/api/v1/exam-patterns?exam_id={exam_id}&limit=1", headers=admin_auth
    )
    assert len(scoped.json()) == 1
    assert scoped.headers["X-Total-Count"] == "2"

    mapping = client.post(
        "/api/v1/exam-subjects",
        json={"exam_id": exam_id, "subject_id": subject_id},
        headers=admin_auth,
    )
    assert mapping.status_code == 201, mapping.text

    mappings = client.get(
        f"/api/v1/exam-subjects?exam_id={exam_id}&limit=1", headers=admin_auth
    )
    assert len(mappings.json()) == 1
    assert mappings.headers["X-Total-Count"] == "1"


def test_topic_total_counts_roots_only(client, admin_auth, subject_id):
    root = client.post(
        "/api/v1/topics",
        json={"subject_id": subject_id, "name": "Root"},
        headers=admin_auth,
    )
    assert root.status_code == 201, root.text
    child = client.post(
        "/api/v1/topics",
        json={
            "subject_id": subject_id,
            "parent_id": root.json()["id"],
            "name": "Child",
        },
        headers=admin_auth,
    )
    assert child.status_code == 201, child.text

    roots = client.get(
        f"/api/v1/topics?subject_id={subject_id}&limit=1", headers=admin_auth
    )
    assert len(roots.json()) == 1
    assert roots.headers["X-Total-Count"] == "1"

    children = client.get(
        f"/api/v1/topics?subject_id={subject_id}&parent_id={root.json()['id']}",
        headers=admin_auth,
    )
    assert children.headers["X-Total-Count"] == "1"


def test_invalid_pagination_params_rejected(client, admin_auth):
    assert (
        client.get("/api/v1/subjects?limit=0", headers=admin_auth).status_code == 422
    )
    assert (
        client.get("/api/v1/subjects?limit=101", headers=admin_auth).status_code == 422
    )
    assert (
        client.get("/api/v1/subjects?skip=-1", headers=admin_auth).status_code == 422
    )
