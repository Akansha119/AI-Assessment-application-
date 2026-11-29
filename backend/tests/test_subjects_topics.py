"""Subject and topic management API tests (Phase 2)."""


def test_update_subject(client, admin_auth, subject_id):
    resp = client.patch(
        f"/api/v1/subjects/{subject_id}",
        json={"name": "Computer Science & IT", "description": "Core technical subject"},
        headers=admin_auth,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["name"] == "Computer Science & IT"


def test_update_subject_duplicate_code_conflict(client, admin_auth, subject_id):
    other = client.post(
        "/api/v1/subjects",
        json={"code": "MATH", "name": "Mathematics"},
        headers=admin_auth,
    )
    assert other.status_code == 201, other.text
    resp = client.patch(
        f"/api/v1/subjects/{subject_id}",
        json={"code": "MATH"},
        headers=admin_auth,
    )
    assert resp.status_code == 409, resp.text


def test_delete_subject_student_forbidden(client, student_auth, subject_id):
    resp = client.delete(f"/api/v1/subjects/{subject_id}", headers=student_auth)
    assert resp.status_code == 403, resp.text


def test_delete_subject_cascades_topics(client, admin_auth, subject_id):
    root = client.post(
        "/api/v1/topics",
        json={"subject_id": subject_id, "name": "Operating Systems"},
        headers=admin_auth,
    )
    assert root.status_code == 201, root.text
    child = client.post(
        "/api/v1/topics",
        json={
            "subject_id": subject_id,
            "parent_id": root.json()["id"],
            "name": "Deadlocks",
        },
        headers=admin_auth,
    )
    assert child.status_code == 201, child.text

    deleted = client.delete(f"/api/v1/subjects/{subject_id}", headers=admin_auth)
    assert deleted.status_code == 204, deleted.text

    topics = client.get(
        f"/api/v1/topics?subject_id={subject_id}", headers=admin_auth
    )
    assert topics.status_code == 200
    assert topics.json() == []


def test_create_topic_hierarchy(client, admin_auth, subject_id):
    root = client.post(
        "/api/v1/topics",
        json={"subject_id": subject_id, "name": "DBMS"},
        headers=admin_auth,
    )
    assert root.status_code == 201, root.text
    child = client.post(
        "/api/v1/topics",
        json={
            "subject_id": subject_id,
            "parent_id": root.json()["id"],
            "name": "Normalization",
        },
        headers=admin_auth,
    )
    assert child.status_code == 201, child.text
    assert child.json()["parent_id"] == root.json()["id"]

    children = client.get(
        f"/api/v1/topics/{root.json()['id']}/children", headers=admin_auth
    )
    assert children.status_code == 200, children.text
    assert [t["name"] for t in children.json()] == ["Normalization"]


def test_create_topic_parent_from_other_subject_404(
    client, admin_auth, subject_id, student_auth
):
    # Create a second subject with its own root topic.
    second = client.post(
        "/api/v1/subjects",
        json={"code": "MATH2", "name": "Mathematics"},
        headers=admin_auth,
    )
    other_root = client.post(
        "/api/v1/topics",
        json={"subject_id": second.json()["id"], "name": "Algebra"},
        headers=admin_auth,
    )
    resp = client.post(
        "/api/v1/topics",
        json={
            "subject_id": subject_id,
            "parent_id": other_root.json()["id"],
            "name": "Invalid child",
        },
        headers=admin_auth,
    )
    assert resp.status_code == 404, resp.text


def test_update_topic_and_move_validation(client, admin_auth, subject_id):
    root = client.post(
        "/api/v1/topics",
        json={"subject_id": subject_id, "name": "Networking"},
        headers=admin_auth,
    )
    child = client.post(
        "/api/v1/topics",
        json={
            "subject_id": subject_id,
            "parent_id": root.json()["id"],
            "name": "OSI Model",
        },
        headers=admin_auth,
    )

    renamed = client.patch(
        f"/api/v1/topics/{child.json()['id']}",
        json={"name": "OSI layers"},
        headers=admin_auth,
    )
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["name"] == "OSI layers"

    # Moving the parent under its own child must be rejected.
    cycle = client.patch(
        f"/api/v1/topics/{root.json()['id']}",
        json={"parent_id": child.json()["id"]},
        headers=admin_auth,
    )
    assert cycle.status_code == 409, cycle.text


def test_delete_topic_with_children_conflict(client, admin_auth, subject_id):
    root = client.post(
        "/api/v1/topics",
        json={"subject_id": subject_id, "name": "DSA"},
        headers=admin_auth,
    )
    child = client.post(
        "/api/v1/topics",
        json={
            "subject_id": subject_id,
            "parent_id": root.json()["id"],
            "name": "Trees",
        },
        headers=admin_auth,
    )

    blocked = client.delete(
        f"/api/v1/topics/{root.json()['id']}", headers=admin_auth
    )
    assert blocked.status_code == 409, blocked.text

    ok = client.delete(f"/api/v1/topics/{child.json()['id']}", headers=admin_auth)
    assert ok.status_code == 204, ok.text
