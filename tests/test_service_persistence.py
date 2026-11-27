"""5C: service layer = lock + clock + salts + SQLite, wrapped around the pure core."""
import itertools
import sqlite3

import pytest

import storage.repository as repo
from core.errors import (
    AuthFailed, DuplicateUsername, InvalidUsername, NotPostAuthor, SelfConnection, UnknownPost,
)
from core.models import Relation, SendOutcome
from service.app_service import AppService
from storage.db import connect, init_schema


def make_service(path: str, start: int = 1000) -> AppService:
    conn = connect(path)
    init_schema(conn)
    clock = itertools.count(start)  # fake clock: every call is one ms later
    salts = itertools.count(1)
    return AppService(
        conn, clock=lambda: next(clock),
        random_bytes=lambda n: next(salts).to_bytes(n, "big"),  # unique, repeatable salts
        pbkdf2_iterations=1000,
    )


def signup(svc: AppService, username: str, name: str = "Test User"):
    return svc.sign_up(username, "password123", name, "B.Tech CSE", 2, "bio", ["Python"])


def test_signup_login_logout_rules(tmp_path):
    svc = make_service(str(tmp_path / "a.db"))
    asha = signup(svc, "Asha")
    assert asha.username == "asha"
    with pytest.raises(DuplicateUsername):
        signup(svc, " ASHA ")
    with pytest.raises(InvalidUsername):
        signup(svc, "x")
    assert svc.login("ASHA", "password123").user_id == asha.user_id
    for u, p in [("asha", "wrongpass1"), ("nobody", "password123")]:
        with pytest.raises(AuthFailed) as e:
            svc.login(u, p)
        assert str(e.value) == "Wrong username or password."  # same message either way


def test_passwords_stored_hashed_and_salted(tmp_path):
    path = str(tmp_path / "a.db")
    svc = make_service(path)
    signup(svc, "asha")
    signup(svc, "ravi")  # same password, different salt
    rows = svc._conn.execute("SELECT pw_hash, pw_salt FROM users").fetchall()
    assert all(b"password123" not in bytes(r["pw_hash"]) for r in rows)
    assert rows[0]["pw_hash"] != rows[1]["pw_hash"] and rows[0]["pw_salt"] != rows[1]["pw_salt"]


def test_default_random_salts_differ(tmp_path):
    conn = connect(str(tmp_path / "b.db"))
    init_schema(conn)
    svc = AppService(conn, pbkdf2_iterations=1000)  # real os.urandom
    signup(svc, "asha")
    signup(svc, "ravi")
    salts = [bytes(r["pw_salt"]) for r in conn.execute("SELECT pw_salt FROM users")]
    assert salts[0] != salts[1] and len(salts[0]) == 16


def test_full_flow_then_restart_gives_identical_state(tmp_path):
    path = str(tmp_path / "app.db")
    svc = make_service(path)
    a, b, c, d = (signup(svc, n, n.title() + " Rao").user_id for n in ("asha", "ravi", "meera", "kiran"))
    assert svc.send_request(a, b) is SendOutcome.SENT
    svc.accept_request(b, a)
    svc.send_request(b, c)
    svc.accept_request(c, b)
    svc.send_request(d, a)  # stays pending
    svc.send_request(a, c)
    svc.reject_request(c, a)
    svc.send_request(c, d)
    svc.cancel_request(c, d)
    svc.send_request(d, c)
    svc.send_request(c, d)  # crossing -> auto-accept
    p1 = svc.create_post(b, "first")
    svc.create_post(c, "second")
    svc.create_post(b, "third")
    svc.delete_post(b, p1.post_id)
    svc.update_profile(a, "Asha Nair", "B.Tech AI", 3, "new bio", ["Go", "Rust"])
    svc.remove_connection(b, c)
    svc.send_request(b, c)  # pending again after removal

    before = svc.snapshot()
    assert svc.invariant_problems() == []
    svc.close()

    svc2 = make_service(path, start=10**6)  # "restart the app"
    assert svc2.snapshot() == before
    assert svc2.invariant_problems() == []
    assert svc2.login("asha", "password123").name == "Asha Nair"
    assert [p.body for p in svc2.feed(a, 10)] == ["third"]  # a is connected to b only
    assert [u.username for u in svc2.search("nair")] == ["asha"]  # trie rebuilt with new name
    assert svc2.search("asha rao") == []  # old name no longer matches
    assert [u.username for u in svc2.incoming_requests(c)[0][:1]] == ["ravi"]


def test_search_graph_features_through_service(tmp_path):
    svc = make_service(str(tmp_path / "a.db"))
    ids = [signup(svc, f"user{i}", f"Person {i}").user_id for i in range(1, 6)]
    for x, y in [(0, 1), (1, 2), (2, 3)]:
        svc.send_request(ids[x], ids[y])
        svc.accept_request(ids[y], ids[x])
    assert svc.degree_between(ids[0], ids[3]) == (3, "3rd")
    assert svc.degree_between(ids[0], ids[4]) == (None, "Not connected")
    assert [u.username for u in svc.chain_between(ids[0], ids[3])] == ["user1", "user2", "user3", "user4"]
    assert [u.username for u in svc.mutual_with(ids[0], ids[2])] == ["user2"]
    assert svc.suggestions(ids[0], 3)[0].user_id == ids[2]
    with pytest.raises(SelfConnection):
        svc.send_request(ids[0], ids[0])


def test_post_rules(tmp_path):
    svc = make_service(str(tmp_path / "a.db"))
    a, b = signup(svc, "asha").user_id, signup(svc, "ravi").user_id
    p = svc.create_post(a, "hello")
    with pytest.raises(NotPostAuthor):
        svc.delete_post(b, p.post_id)
    with pytest.raises(UnknownPost):
        svc.delete_post(a, 999)
    svc.delete_post(a, p.post_id)
    assert svc.my_posts(a) == []


def test_clock_going_backwards_does_not_break_post_order(tmp_path):
    conn = connect(str(tmp_path / "a.db"))
    init_schema(conn)
    times = iter([500, 500, 400, 300, 200])  # signup, post, post, post (clock jumps back)
    svc = AppService(conn, clock=lambda: next(times), pbkdf2_iterations=1000)
    a = signup(svc, "asha").user_id
    stamps = [svc.create_post(a, f"p{i}").created_at for i in range(3)]
    assert stamps == sorted(stamps)


def test_failed_write_leaves_memory_and_disk_unchanged(tmp_path, monkeypatch):
    path = str(tmp_path / "a.db")
    svc = make_service(path)
    a, b = signup(svc, "asha").user_id, signup(svc, "ravi").user_id
    svc.send_request(a, b)
    before = svc.snapshot()

    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr(repo, "insert_connection", boom)
    with pytest.raises(sqlite3.OperationalError):
        svc.accept_request(b, a)
    assert svc.snapshot() == before  # memory untouched
    assert svc.relation(b, a) is Relation.PENDING_IN
    rows = svc._conn.execute("SELECT COUNT(*) FROM connection_requests").fetchone()[0]
    assert rows == 1  # the request delete was rolled back with the failed insert
    monkeypatch.undo()
    svc.accept_request(b, a)  # and it still works afterwards
    assert svc.connections_of(a)[0].user_id == b


def test_corrupt_stored_data_is_refused(tmp_path):
    path = str(tmp_path / "a.db")
    svc = make_service(path)
    a, b = signup(svc, "asha").user_id, signup(svc, "ravi").user_id
    svc.send_request(a, b)
    with svc._conn:  # sneak in a conflicting row: connected AND pending
        repo.insert_connection(svc._conn, a, b, 1)
    svc.close()
    with pytest.raises(ValueError):  # restore_connection sees the pending pair first
        make_service(path)
