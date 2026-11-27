import itertools
import random

import pytest

from core.errors import NotPostAuthor, UnknownPost
from core.feed import PostStore, build_feed
from tests.helpers import make_graph


def test_feed_basic_order_and_scope():
    g = make_graph(4, [(1, 2), (1, 3)])  # user 4 is a stranger
    s = PostStore()
    s.add(2, "a", 10, 1)
    s.add(3, "b", 20, 2)
    s.add(2, "c", 30, 3)
    s.add(4, "stranger", 40, 4)
    s.add(1, "mine", 50, 5)
    assert [p.body for p in build_feed(g, s, 1, 10)] == ["c", "b", "a"]
    assert [p.body for p in build_feed(g, s, 1, 2)] == ["c", "b"]


def test_delete_rules_and_effect_on_feed():
    g = make_graph(2, [(1, 2)])
    s = PostStore()
    s.add(2, "x", 1, 1)
    s.add(2, "y", 2, 2)
    with pytest.raises(NotPostAuthor):
        s.delete(1, 1)
    with pytest.raises(UnknownPost):
        s.delete(2, 99)
    s.delete(2, 1)
    assert [p.body for p in build_feed(g, s, 1, 10)] == ["y"]
    assert [p.body for p in s.by_author(2)] == ["y"]


def test_removed_connection_leaves_feed():
    g = make_graph(2, [(1, 2)])
    s = PostStore()
    s.add(2, "x", 1, 1)
    g.remove_connection(1, 2)
    assert build_feed(g, s, 1, 10) == []


def test_add_must_be_in_time_order():
    s = PostStore()
    s.add(1, "a", 10, 5)
    with pytest.raises(ValueError):
        s.add(1, "b", 5, 6)


def test_feed_matches_brute_force_and_pagination():
    rng = random.Random(11)
    n = 10
    for _ in range(30):
        edges = [(a, b) for a, b in itertools.combinations(range(1, n + 1), 2) if rng.random() < 0.3]
        g = make_graph(n, edges)
        s = PostStore()
        ts = 0
        for pid in range(1, 80):
            ts += rng.randint(0, 3)  # equal timestamps exercise the id tie-break
            s.add(rng.randint(1, n), f"p{pid}", ts, pid)
        for u in range(1, n + 1):
            friends = g.neighbors(u)
            expected = sorted((p for f in friends for p in s.posts_of(f)),
                              key=lambda p: (p.created_at, p.post_id), reverse=True)
            assert build_feed(g, s, u, 1000) == expected
            page1 = build_feed(g, s, u, 5)
            assert page1 == expected[:5]
            if page1:
                last = page1[-1]
                page2 = build_feed(g, s, u, 5, before=(last.created_at, last.post_id))
                assert page2 == expected[5:10]
