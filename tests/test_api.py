"""5D: every endpoint group is exercised with a success, a validation failure and a domain error."""
import pytest
from fastapi.testclient import TestClient

from service.app_service import AppService
from storage.db import connect, init_schema
from web.app import create_app

PW = "password123"


@pytest.fixture()
def svc() -> AppService:
    conn = connect(":memory:")
    init_schema(conn)
    return AppService(conn, pbkdf2_iterations=1000)


def new_client(svc: AppService, **kw) -> TestClient:
    return TestClient(create_app(svc, secret_key="test-secret", **kw), **({"raise_server_exceptions": False}))


@pytest.fixture()
def client(svc: AppService) -> TestClient:
    return new_client(svc)


def signup(c: TestClient, username: str, name: str = "Test User") -> dict:
    r = c.post("/api/auth/signup", json={"username": username, "password": PW, "name": name,
                                         "programme": "B.Tech CSE", "year": 2, "bio": "hi", "skills": ["Python"]})
    assert r.status_code == 201, r.text
    return r.json()


def pair(svc: AppService):
    """Two logged-in clients (asha, ravi) sharing one service."""
    a, b = new_client(svc), new_client(svc)
    return a, signup(a, "asha", "Asha Rao"), b, signup(b, "ravi", "Ravi Kumar")


def err(r) -> tuple[int, str]:
    assert set(r.json()) == {"error"}  # one envelope everywhere
    return r.status_code, r.json()["error"]["code"]


def test_health_and_unknown_route(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert err(client.get("/api/nope")) == (404, "not_found")


def test_auth_flow(client):
    u = signup(client, "asha")
    assert u["username"] == "asha" and "password" not in u and "pw_hash" not in u
    assert client.get("/api/auth/me").json()["user_id"] == u["user_id"]
    assert client.post("/api/auth/logout").status_code == 204
    assert err(client.get("/api/auth/me")) == (401, "not_authenticated")
    assert client.post("/api/auth/login", json={"username": "ASHA", "password": PW}).status_code == 200


def test_auth_errors(client):
    signup(client, "asha")
    r = client.post("/api/auth/signup", json={"username": "asha", "password": PW, "name": "x", "programme": "y", "year": 1})
    assert err(r) == (409, "duplicate_username")
    r = client.post("/api/auth/signup", json={"username": "x", "password": PW, "name": "n", "programme": "p", "year": 1})
    assert err(r) == (422, "invalid_username")
    r = client.post("/api/auth/signup", json={"username": "okname", "password": "short", "name": "n", "programme": "p", "year": 1})
    assert err(r) == (422, "weak_password")
    r = client.post("/api/auth/signup", json={"username": "okname", "password": PW, "name": "n"})  # missing fields
    assert err(r) == (422, "validation_error")
    fields = {d["field"] for d in r.json()["error"]["details"]}
    assert fields == {"programme", "year"}
    r = client.post("/api/auth/signup", json={"username": "okname", "password": PW, "name": "n",
                                              "programme": "p", "year": 1, "is_admin": True})
    assert err(r) == (422, "validation_error")  # unknown fields forbidden
    assert err(client.post("/api/auth/login", json={"username": "asha", "password": "wrong-pass"})) == (401, "auth_failed")
    assert err(client.post("/api/auth/login", json={"username": "ghost", "password": PW})) == (401, "auth_failed")


def test_endpoints_require_login(client):
    for method, path in [("get", "/api/feed"), ("get", "/api/connections"), ("get", "/api/search?q=a"),
                         ("get", "/api/network/suggestions"), ("post", "/api/posts"), ("get", "/api/users/1")]:
        assert err(getattr(client, method)(path)) == (401, "not_authenticated")


def test_profile_view_and_update(svc):
    a, ua, b, ub = pair(svc)
    view = b.get(f"/api/users/{ua['user_id']}").json()
    assert view["user"]["skills"] == ["Python"] and view["relation"] == "none" and view["connection_count"] == 0
    r = a.put("/api/users/me", json={"name": "Asha Nair", "programme": "B.Tech AI", "year": 3, "bio": "new", "skills": ["Go"]})
    assert r.status_code == 200 and r.json()["name"] == "Asha Nair"
    assert err(a.put("/api/users/me", json={"name": "", "programme": "p", "year": 3})) == (422, "invalid_profile")
    assert err(a.get("/api/users/999")) == (404, "unknown_user")


def test_connection_lifecycle(svc):
    a, ua, b, ub = pair(svc)
    r = a.post("/api/requests", json={"receiver_id": ub["user_id"]})
    assert r.status_code == 201 and r.json() == {"outcome": "sent", "relation": "pending_out"}
    assert [x["user"]["username"] for x in b.get("/api/requests/incoming").json()] == ["asha"]
    assert [x["username"] for x in a.get("/api/requests/outgoing").json()] == ["ravi"]
    assert err(a.post("/api/requests", json={"receiver_id": ub["user_id"]})) == (409, "duplicate_request")
    assert err(a.post("/api/requests", json={"receiver_id": ua["user_id"]})) == (400, "self_connection")
    assert err(a.post("/api/requests", json={"receiver_id": 0})) == (422, "validation_error")
    assert err(a.post(f"/api/requests/{ub['user_id']}/accept")) == (404, "no_pending_request")  # sender cannot accept
    assert b.post(f"/api/requests/{ua['user_id']}/accept").json() == {"relation": "connected"}
    assert [x["username"] for x in a.get("/api/connections").json()] == ["ravi"]
    assert err(a.post("/api/requests", json={"receiver_id": ub["user_id"]})) == (409, "already_connected")
    assert a.delete(f"/api/connections/{ub['user_id']}").status_code == 204
    assert err(a.delete(f"/api/connections/{ub['user_id']}")) == (404, "not_connected")


def test_reject_cancel_and_crossing(svc):
    a, ua, b, ub = pair(svc)
    a.post("/api/requests", json={"receiver_id": ub["user_id"]})
    assert b.post(f"/api/requests/{ua['user_id']}/reject").json() == {"relation": "none"}
    a.post("/api/requests", json={"receiver_id": ub["user_id"]})
    assert a.delete(f"/api/requests/{ub['user_id']}").status_code == 204
    a.post("/api/requests", json={"receiver_id": ub["user_id"]})
    r = b.post("/api/requests", json={"receiver_id": ua["user_id"]})  # crossing
    assert r.json() == {"outcome": "auto_accepted", "relation": "connected"}


def test_network_intelligence_and_mutuals(svc):
    clients = [new_client(svc) for _ in range(4)]
    users = [signup(c, f"user{i}", f"Person {i}") for i, c in enumerate(clients)]
    ids = [u["user_id"] for u in users]
    for x, y in [(0, 1), (1, 2), (2, 3)]:  # chain 0-1-2-3
        clients[x].post("/api/requests", json={"receiver_id": ids[y]})
        clients[y].post(f"/api/requests/{ids[x]}/accept")
    p = clients[0].get(f"/api/network/path/{ids[3]}").json()
    assert (p["degree"], p["label"]) == (3, "3rd") and [u["username"] for u in p["chain"]] == ["user0", "user1", "user2", "user3"]
    assert clients[0].get(f"/api/network/path/{ids[0]}").json()["label"] == "You"
    assert [u["username"] for u in clients[0].get(f"/api/connections/mutual/{ids[2]}").json()] == ["user1"]
    s = clients[0].get("/api/network/suggestions").json()
    assert s[0]["user"]["username"] == "user2" and s[0]["mutual_count"] == 1
    assert s[0]["union_size"] == 2 and s[0]["jaccard"] == 0.5  # N(0)={1}, N(2)={1,3} -> 1/2
    assert err(clients[0].get("/api/network/suggestions?limit=0")) == (422, "validation_error")
    assert err(clients[0].get("/api/network/path/999")) == (404, "unknown_user")


def test_posts_and_feed_pagination(svc):
    a, ua, b, ub = pair(svc)
    a.post("/api/requests", json={"receiver_id": ub["user_id"]})
    b.post(f"/api/requests/{ua['user_id']}/accept")
    ids = [b.post("/api/posts", json={"body": f"post {i}"}).json()["post_id"] for i in range(5)]
    assert err(b.post("/api/posts", json={"body": "   "})) == (422, "invalid_post")
    page = a.get("/api/feed?limit=2").json()
    assert [p["body"] for p in page["posts"]] == ["post 4", "post 3"] and page["posts"][0]["author"]["username"] == "ravi"
    cur = page["next_cursor"]
    page2 = a.get(f"/api/feed?limit=2&before_ts={cur['created_at']}&before_id={cur['post_id']}").json()
    assert [p["body"] for p in page2["posts"]] == ["post 2", "post 1"]
    cur = page2["next_cursor"]
    page3 = a.get(f"/api/feed?limit=2&before_ts={cur['created_at']}&before_id={cur['post_id']}").json()
    assert [p["body"] for p in page3["posts"]] == ["post 0"] and page3["next_cursor"] is None
    assert err(a.get("/api/feed?before_ts=5")) == (422, "invalid_cursor")
    assert err(a.get("/api/feed?limit=999")) == (422, "validation_error")
    assert err(a.delete(f"/api/posts/{ids[0]}")) == (403, "not_post_author")  # a cannot delete b's post
    assert b.delete(f"/api/posts/{ids[0]}").status_code == 204
    assert err(b.delete(f"/api/posts/{ids[0]}")) == (404, "unknown_post")
    assert len(b.get("/api/posts/mine").json()) == 4
    assert a.get("/api/posts/mine").json() == []  # a's own posts only


def test_search_with_relation(svc):
    a, ua, b, ub = pair(svc)
    hits = a.get("/api/search?q=ra").json()
    # 'ra' matches Asha via her surname "Rao" (relation: self) and Ravi via his first name
    assert [(h["user"]["username"], h["relation"]) for h in hits] == [("asha", "self"), ("ravi", "none")]
    assert {h["user"]["username"] for h in a.get("/api/search?q=RAO").json()} == {"asha"}
    assert a.get("/api/search?q=").json() == []
    assert err(a.get("/api/search?limit=500")) == (422, "validation_error")


def test_unexpected_error_does_not_leak_details(svc, monkeypatch):
    a, _, _, _ = pair(svc)
    monkeypatch.setattr(AppService, "connections_of", lambda self, u: 1 / 0)
    r = a.get("/api/connections")
    assert err(r) == (500, "internal_error") and "ZeroDivision" not in r.text and "Traceback" not in r.text


def test_session_cookie_flags(svc):
    c = new_client(svc)
    r = c.post("/api/auth/signup", json={"username": "asha", "password": PW, "name": "n", "programme": "p", "year": 1})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_cors_only_for_the_frontend_origin(client):
    ok = client.options("/api/health", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.options("/api/health", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in bad.headers


def test_serves_built_frontend_with_spa_fallback(svc, tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>app</html>")
    (tmp_path / "assets" / "x.js").write_text("console.log(1)")
    c = new_client(svc, frontend_dist=tmp_path)
    assert c.get("/").text == "<html>app</html>"
    assert c.get("/network/suggestions-page").text == "<html>app</html>"  # client route -> index.html
    assert c.get("/assets/x.js").text == "console.log(1)"
    assert c.get("/..%2f..%2fetc/passwd").text == "<html>app</html>"  # no traversal outside dist
    assert err(c.get("/api/unknown")) == (404, "not_found")
    assert c.get("/api/health").json() == {"status": "ok"}
