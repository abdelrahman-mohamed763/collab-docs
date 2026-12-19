from app.database import SessionLocal
from app.seed import init_db


def test_demo_document_is_shared_alice_to_bob_and_not_duplicated(client, users, monkeypatch):
    monkeypatch.setenv("SEED_DEMO_DOC", "1")
    init_db()
    init_db()  # a second cold start must not create another copy

    alice = client.get("/api/documents", headers=users["alice"]).json()
    bob = client.get("/api/documents", headers=users["bob"]).json()
    carol = client.get("/api/documents", headers=users["carol"]).json()

    assert len(alice["owned"]) == 1
    doc_id = alice["owned"][0]["id"]
    assert [d["id"] for d in bob["shared"]] == [doc_id]
    assert carol["owned"] == [] and carol["shared"] == []
    assert client.get(f"/api/documents/{doc_id}", headers=users["carol"]).status_code == 403


def test_renaming_demo_document_does_not_reseed_it(client, users, monkeypatch):
    monkeypatch.setenv("SEED_DEMO_DOC", "1")
    init_db()
    doc_id = client.get("/api/documents", headers=users["alice"]).json()["owned"][0]["id"]
    client.patch(f"/api/documents/{doc_id}/title", json={"title": "Renamed"}, headers=users["alice"])

    init_db()  # next cold start
    owned = client.get("/api/documents", headers=users["alice"]).json()["owned"]
    assert [d["title"] for d in owned] == ["Renamed"]


def test_users_are_seeded_once(client):
    init_db()
    init_db()
    assert len(client.get("/api/users").json()) == 3


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}
