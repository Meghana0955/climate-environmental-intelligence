import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app

ARTICLE = (
    "# Wetland Carbon\n\n"
    "Wetlands store large amounts of carbon in waterlogged soils. Peatlands cover a small share of land "
    "but hold more carbon than all the world's forests combined. Draining them releases it as CO2.\n\n"
    "## Restoration\n\nRewetting drained peatland is one of the cheapest ways to cut emissions."
)


def sign_up(client, email):
    assert client.post("/api/auth/register", json={"email": email, "name": "T", "password": "correct-horse-1"}).status_code == 201


@pytest.fixture
def admin(db_client, test_engine):
    sign_up(db_client, "admin@example.com")
    with test_engine.begin() as conn:
        conn.execute(text("UPDATE users SET role='admin' WHERE email='admin@example.com'"))
    yield db_client
    with test_engine.begin() as conn:
        conn.execute(text("TRUNCATE documents RESTART IDENTITY CASCADE"))


def upload(client, name="wetlands.md", content=ARTICLE, **kw):
    return client.post("/api/admin/documents", files={"file": (name, content.encode(), "text/plain")}, **kw)


def test_regular_user_is_forbidden(db_client):
    sign_up(db_client, "user@example.com")
    assert db_client.get("/api/admin/documents").status_code == 403
    assert upload(db_client).status_code == 403


def test_anonymous_is_unauthorised(db_client):
    assert db_client.get("/api/admin/documents").status_code == 401


def test_upload_list_and_delete(admin):
    res = upload(admin)
    assert res.status_code == 201
    body = res.json()
    assert body["title"] == "Wetland Carbon" and body["chunks"] >= 1 and body["source"] == "wetlands.md"

    listed = admin.get("/api/admin/documents").json()
    assert [d["source"] for d in listed] == ["wetlands.md"]
    assert admin.delete(f"/api/admin/documents/{body['id']}").status_code == 204
    assert admin.get("/api/admin/documents").json() == []


def test_reupload_replaces_instead_of_duplicating(admin):
    upload(admin)
    upload(admin, content=ARTICLE + "\n\nPeat fires can burn for months.")
    assert len(admin.get("/api/admin/documents").json()) == 1


def test_uploaded_document_becomes_searchable(admin):
    from app.db.session import get_db
    from app.services.retriever import retrieve_relevant_documents

    upload(admin)
    override = app.dependency_overrides[get_db]
    db = next(override())
    try:
        hits = retrieve_relevant_documents(db, "how much carbon do peatlands hold?", top_k=3)
    finally:
        db.close()
    assert hits[0]["source"] == "wetlands.md"


@pytest.mark.parametrize(
    "name,content,code",
    [
        ("notes.pdf", "x", 415),
        ("empty.txt", "   ", 400),
        ("big.txt", "a" * (200 * 1024 + 10), 413),
    ],
)
def test_rejects_bad_uploads(admin, name, content, code):
    assert upload(admin, name=name, content=content).status_code == code


def test_non_utf8_rejected(admin):
    res = admin.post("/api/admin/documents", files={"file": ("bad.txt", b"\xff\xfe\x00bad", "text/plain")})
    assert res.status_code == 400


def test_path_traversal_in_filename_is_neutralised(admin):
    assert upload(admin, name="../../etc/evil.txt").json()["source"] == "evil.txt"
