import app.main as main


def test_users_list_is_public(client):
    r = client.get("/api/users")
    assert r.status_code == 200
    assert [u["email"] for u in r.json()] == ["alice@demo.com", "bob@demo.com", "carol@demo.com"]


def test_unknown_api_path_is_404_not_index_html(client, tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<html>app</html>")
    monkeypatch.setattr(main, "FRONTEND_DIST", tmp_path)
    r = client.get("/api/nope")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/json")


def test_serves_built_frontend_with_spa_fallback(client, tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<html>app</html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    monkeypatch.setattr(main, "FRONTEND_DIST", tmp_path)

    assert client.get("/").text == "<html>app</html>"
    assert client.get("/doc/42").text == "<html>app</html>"  # deep link -> index.html
    assert client.get("/assets/app.js").text == "console.log(1)"
    # Path traversal must not escape the dist folder.
    assert client.get("/..%2Fsecret.txt").text == "<html>app</html>"
