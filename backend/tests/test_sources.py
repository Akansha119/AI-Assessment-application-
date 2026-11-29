"""Source repository tests: metadata, versions, uploads, chunks, RBAC."""
from tests.helpers import create_source

TEXT = (
    "The Indus Valley Civilisation was a Bronze Age civilisation.\n\n"
    "It flourished in the north-western regions of South Asia.\n\n"
    "Major cities include Harappa and Mohenjo-daro."
)


def test_source_crud_and_duplicate_title(client, admin_auth):
    resp = create_source(client, admin_auth)
    assert resp.status_code == 201, resp.text
    source = resp.json()
    assert source["title"] == "NCERT History"
    assert source["is_active"] is True

    duplicate = create_source(client, admin_auth)
    assert duplicate.status_code == 409

    listing = client.get("/api/v1/sources", headers=admin_auth)
    assert listing.status_code == 200
    assert listing.headers["X-Total-Count"] == "1"

    patched = client.patch(
        f"/api/v1/sources/{source['id']}",
        json={"edition": "2nd", "is_disputed": True},
        headers=admin_auth,
    )
    assert patched.status_code == 200
    assert patched.json()["edition"] == "2nd"
    assert patched.json()["is_disputed"] is True

    retired = client.delete(f"/api/v1/sources/{source['id']}", headers=admin_auth)
    assert retired.status_code == 204
    assert (
        client.get(f"/api/v1/sources/{source['id']}", headers=admin_auth).status_code
        == 404
    )


def test_upload_text_document_creates_chunks(client, admin_auth):
    source = create_source(client, admin_auth).json()
    upload = client.post(
        f"/api/v1/sources/{source['id']}/documents",
        files={"file": ("history.txt", TEXT.encode("utf-8"), "text/plain")},
        data={"version_label": "v1"},
        headers=admin_auth,
    )
    assert upload.status_code == 201, upload.text
    document = upload.json()
    assert document["filename"] == "history.txt"
    assert document["size_bytes"] == len(TEXT.encode("utf-8"))

    chunks = client.get(
        f"/api/v1/sources/{source['id']}/chunks", headers=admin_auth
    )
    assert chunks.status_code == 200
    assert int(chunks.headers["X-Total-Count"]) >= 1
    assert "Indus" in chunks.json()[0]["content"]

    duplicate = client.post(
        f"/api/v1/sources/{source['id']}/documents",
        files={"file": ("copy.txt", TEXT.encode("utf-8"), "text/plain")},
        headers=admin_auth,
    )
    assert duplicate.status_code == 409

    missing = client.post(
        "/api/v1/sources/00000000-0000-0000-0000-000000000000/documents",
        files={"file": ("x.txt", b"hello", "text/plain")},
        headers=admin_auth,
    )
    assert missing.status_code == 404


def test_binary_document_accepted_without_chunks(client, admin_auth):
    source = create_source(client, admin_auth).json()
    upload = client.post(
        f"/api/v1/sources/{source['id']}/documents",
        files={"file": ("scan.pdf", b"%PDF-1.4 fake bytes", "application/pdf")},
        headers=admin_auth,
    )
    assert upload.status_code == 201
    chunks = client.get(
        f"/api/v1/sources/{source['id']}/chunks", headers=admin_auth
    )
    assert chunks.json() == []
    assert chunks.headers["X-Total-Count"] == "0"


def test_source_versions(client, admin_auth):
    source = create_source(client, admin_auth).json()
    created = client.post(
        f"/api/v1/sources/{source['id']}/versions",
        data={"version_label": "2024-edition", "notes": "Revised"},
        headers=admin_auth,
    )
    assert created.status_code == 201, created.text
    assert created.json()["version_label"] == "2024-edition"

    listing = client.get(
        f"/api/v1/sources/{source['id']}/versions", headers=admin_auth
    )
    assert listing.status_code == 200
    assert listing.headers["X-Total-Count"] == "1"

    missing = client.post(
        "/api/v1/sources/00000000-0000-0000-0000-000000000000/versions",
        data={"version_label": "x"},
        headers=admin_auth,
    )
    assert missing.status_code == 404


def test_source_writes_require_admin(client, admin_auth, student_auth):
    assert create_source(client, student_auth).status_code == 403
    source = create_source(client, admin_auth).json()
    assert (
        client.patch(
            f"/api/v1/sources/{source['id']}",
            json={"edition": "3rd"},
            headers=student_auth,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/sources/{source['id']}/documents",
            files={"file": ("x.txt", b"hello", "text/plain")},
            headers=student_auth,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/sources/{source['id']}/chunks", headers=student_auth
        ).status_code
        == 403
    )
