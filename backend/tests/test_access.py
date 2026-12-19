def create_doc(client, headers, title="Alice's notes", content="<p>secret</p>"):
    r = client.post("/api/documents", json={"title": title, "content_html": content}, headers=headers)
    assert r.status_code == 201
    return r.json()["id"]


def test_missing_header_is_401(client):
    assert client.get("/api/documents").status_code == 401


def test_unknown_user_is_401(client):
    assert client.get("/api/documents", headers={"X-User-Id": "999"}).status_code == 401


def test_owner_can_read(client, users):
    doc_id = create_doc(client, users["alice"])
    r = client.get(f"/api/documents/{doc_id}", headers=users["alice"])
    assert r.status_code == 200
    assert r.json()["content_html"] == "<p>secret</p>"


def test_non_shared_user_gets_403(client, users):
    doc_id = create_doc(client, users["alice"])
    h = users["bob"]
    assert client.get(f"/api/documents/{doc_id}", headers=h).status_code == 403
    assert client.patch(f"/api/documents/{doc_id}/title", json={"title": "x"}, headers=h).status_code == 403
    assert client.put(f"/api/documents/{doc_id}/content", json={"content_html": "x"}, headers=h).status_code == 403


def test_shared_user_can_read(client, users):
    doc_id = create_doc(client, users["alice"])
    r = client.post(f"/api/documents/{doc_id}/shares", json={"email": "bob@demo.com"}, headers=users["alice"])
    assert r.status_code == 200

    r = client.get(f"/api/documents/{doc_id}", headers=users["bob"])
    assert r.status_code == 200
    assert r.json()["content_html"] == "<p>secret</p>"

    # Sharing with Bob does not give Carol access.
    assert client.get(f"/api/documents/{doc_id}", headers=users["carol"]).status_code == 403


def test_only_owner_can_share(client, users):
    doc_id = create_doc(client, users["alice"])
    client.post(f"/api/documents/{doc_id}/shares", json={"email": "bob@demo.com"}, headers=users["alice"])
    # Bob has access but is not the owner, so he can't re-share.
    r = client.post(f"/api/documents/{doc_id}/shares", json={"email": "carol@demo.com"}, headers=users["bob"])
    assert r.status_code == 403


def test_lists_are_separate(client, users):
    doc_id = create_doc(client, users["alice"])
    client.post(f"/api/documents/{doc_id}/shares", json={"email": "bob@demo.com"}, headers=users["alice"])

    alice = client.get("/api/documents", headers=users["alice"]).json()
    bob = client.get("/api/documents", headers=users["bob"]).json()
    assert [d["id"] for d in alice["owned"]] == [doc_id] and alice["shared"] == []
    assert bob["owned"] == [] and [d["id"] for d in bob["shared"]] == [doc_id]


def test_missing_doc_is_404(client, users):
    assert client.get("/api/documents/12345", headers=users["alice"]).status_code == 404


def test_upload_txt_and_md(client, users):
    r = client.post("/api/documents/upload", files={"file": ("plan.md", b"# Hello\n\nworld")}, headers=users["alice"])
    assert r.status_code == 201
    assert r.json()["title"] == "plan"
    assert "<h1>Hello</h1>" in r.json()["content_html"]

    r = client.post("/api/documents/upload", files={"file": ("a.txt", b"<b>hi</b>")}, headers=users["alice"])
    assert r.status_code == 201
    assert r.json()["content_html"] == "<p>&lt;b&gt;hi&lt;/b&gt;</p>"


def test_upload_rejects_bad_type_and_size(client, users):
    r = client.post("/api/documents/upload", files={"file": ("x.pdf", b"%PDF")}, headers=users["alice"])
    assert r.status_code == 415
    assert ".txt and .md" in r.json()["detail"]

    big = b"a" * (1024 * 1024 + 1)
    r = client.post("/api/documents/upload", files={"file": ("big.txt", big)}, headers=users["alice"])
    assert r.status_code == 413
    assert "1 MB" in r.json()["detail"]


def test_content_is_sanitized_on_update_and_md_upload(client, users):
    doc_id = create_doc(client, users["alice"])
    dirty = '<p>Hello <strong>world</strong></p><script>alert(1)</script><p onclick="steal()">Click me</p>'

    r = client.put(f"/api/documents/{doc_id}/content", json={"content_html": dirty}, headers=users["alice"])
    assert r.status_code == 200
    html = r.json()["content_html"]
    assert html == "<p>Hello <strong>world</strong></p><p>Click me</p>"
    assert "<script" not in html and "alert" not in html and "onclick" not in html

    # What's stored (not just the response) is clean.
    assert client.get(f"/api/documents/{doc_id}", headers=users["alice"]).json()["content_html"] == html

    # Markdown passes raw HTML through, so the .md upload path must sanitize too.
    md = b'# Title\n\nSafe paragraph\n\n<script>alert(1)</script>\n\n<p onclick="steal()">Hi</p>'
    r = client.post("/api/documents/upload", files={"file": ("x.md", md)}, headers=users["alice"])
    assert r.status_code == 201
    html = r.json()["content_html"]
    assert "<h1>Title</h1>" in html and "<p>Safe paragraph</p>" in html and "<p>Hi</p>" in html
    assert "<script" not in html and "alert" not in html and "onclick" not in html
