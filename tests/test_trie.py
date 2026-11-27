import random

from core.models import User
from core.trie import Trie, index_user, search_users, unindex_user
from tests.helpers import make_graph


def user(uid: int, username: str, name: str) -> User:
    return User(uid, username, name, "CSE", 1, "", (), 0)


def test_prefix_on_username_name_words_and_full_name():
    g = make_graph(0, [])
    t = Trie()
    for u in [user(1, "asha_r", "Asha Rao"), user(2, "ravi99", "Ravi Kumar"), user(3, "ashwin", "Ashwin Rao")]:
        g.add_user(u)
        index_user(t, u)
    assert search_users(t, g, "ash", 10) == [1, 3]  # asha_r, ashwin (key order)
    assert search_users(t, g, "RAO", 10) == [1, 3]  # second word of the name, case-insensitive
    assert search_users(t, g, "asha r", 10) == [1]  # full-name prefix
    assert search_users(t, g, "ravi99", 10)[0] == 2  # exact username first
    assert search_users(t, g, "zzz", 10) == [] and search_users(t, g, "  ", 10) == []
    assert search_users(t, g, "a", 1) == [1]  # limit respected


def test_exact_username_listed_first():
    g = make_graph(0, [])
    t = Trie()
    for u in [user(1, "abc", "Zed"), user(2, "ab", "Ab Person")]:
        g.add_user(u)
        index_user(t, u)
    assert search_users(t, g, "ab", 5) == [2, 1]  # exact username 'ab' first


def test_unindex_removes_and_prunes():
    t = Trie()
    u = user(1, "asha", "Asha Rao")
    index_user(t, u)
    unindex_user(t, u)
    assert t.search_prefix("a", 10) == [] and t._root.children == {}
    t.remove("never-inserted", 1)  # no error


def test_matches_brute_force():
    rng = random.Random(5)
    letters = "abc"
    users = [user(i, f"u{i}x", " ".join("".join(rng.choice(letters) for _ in range(rng.randint(1, 4)))
                                         for _ in range(rng.randint(1, 3)))) for i in range(1, 60)]
    t = Trie()
    for u in users:
        index_user(t, u)
    for _ in range(200):
        q = "".join(rng.choice(letters) for _ in range(rng.randint(1, 3)))
        expected = {u.user_id for u in users
                    if any(k.startswith(q) for k in {u.username, u.name.lower(), *u.name.lower().split()})}
        assert set(t.search_prefix(q, 1000)) == expected
