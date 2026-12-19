from app.database import SessionLocal
from app.main import seed_demo_document


def test_demo_document_is_shared_alice_to_bob_and_not_duplicated(client, users):
    with SessionLocal() as db:
        seed_demo_document(db)
        seed_demo_document(db)  # restart: must not create a second copy

    alice = client.get("/api/documents", headers=users["alice"]).json()
    bob = client.get("/api/documents", headers=users["bob"]).json()
    carol = client.get("/api/documents", headers=users["carol"]).json()

    assert len(alice["owned"]) == 1
    doc_id = alice["owned"][0]["id"]
    assert [d["id"] for d in bob["shared"]] == [doc_id]
    assert carol["owned"] == [] and carol["shared"] == []
    assert client.get(f"/api/documents/{doc_id}", headers=users["carol"]).status_code == 403


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}
