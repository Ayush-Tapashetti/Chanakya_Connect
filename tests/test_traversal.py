import itertools
import random

from core.traversal import degree_of_connection, ordinal_label, shortest_path, suggest_people
from tests.helpers import make_graph


def test_line_graph_paths_and_degrees():
    g = make_graph(6, [(1, 2), (2, 3), (3, 4), (4, 5)])  # user 6 isolated
    assert shortest_path(g, 1, 3) == [1, 2, 3]
    assert shortest_path(g, 1, 1) == [1]
    assert degree_of_connection(g, 1, 2) == 1
    assert degree_of_connection(g, 1, 5) == 4
    assert degree_of_connection(g, 1, 6) is None
    assert shortest_path(g, 1, 6) is None


def test_ordinal_labels():
    assert [ordinal_label(d) for d in (1, 2, 3, 4, 11, 12, 13, 21, 22, 23)] == [
        "1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "23rd"]
    assert ordinal_label(None) == "Not connected" and ordinal_label(0) == "You"


def test_chain_is_deterministic_on_ties():
    g = make_graph(4, [(1, 2), (1, 3), (2, 4), (3, 4)])  # two equal routes 1-2-4 and 1-3-4
    assert shortest_path(g, 1, 4) == [1, 2, 4]  # smaller neighbour id first


def test_bfs_matches_floyd_warshall_on_random_graphs():
    rng = random.Random(3)
    n = 14
    for _ in range(25):
        edges = [(a, b) for a, b in itertools.combinations(range(1, n + 1), 2) if rng.random() < 0.15]
        g = make_graph(n, edges)
        inf = 10**9
        dist = {(a, b): (0 if a == b else 1 if (min(a, b), max(a, b)) in set(edges) else inf)
                for a in range(1, n + 1) for b in range(1, n + 1)}
        for k, i, j in itertools.product(range(1, n + 1), repeat=3):  # independent algorithm
            dist[i, j] = min(dist[i, j], dist[i, k] + dist[k, j])
        for a, b in itertools.product(range(1, n + 1), repeat=2):
            d = degree_of_connection(g, a, b)
            assert d == (None if dist[a, b] >= inf else dist[a, b])
            path = shortest_path(g, a, b)
            if path:  # every consecutive pair must really be an edge
                assert all(y in g.neighbors(x) for x, y in zip(path, path[1:]))


def test_suggestions_hand_computed():
    # N(1)={2,3}; 4 shares {2,3}, N(4)={2,3} -> 2/2 = 1.0 ; 5 shares {3}, N(5)={3,6} -> 1/3
    g = make_graph(6, [(1, 2), (1, 3), (2, 4), (3, 4), (3, 5), (5, 6)])
    s = suggest_people(g, 1, 2)
    assert [(x.user_id, round(x.jaccard, 4), x.mutual_count, x.mutual_ids) for x in s] == [
        (4, 1.0, 2, (2, 3)), (5, 0.3333, 1, (3,))]
    padded = suggest_people(g, 1, 3)  # fallback adds the remaining user (6)
    assert [x.user_id for x in padded] == [4, 5, 6] and padded[2].reason == "popular on campus"


def test_suggestions_exclusions_and_tiebreak():
    g = make_graph(6, [(1, 2), (2, 3), (2, 4), (2, 5), (1, 6)])
    g.send_request(1, 3, 0)  # pending out -> excluded
    g.send_request(4, 1, 0)  # pending in  -> excluded
    s = suggest_people(g, 1, 10)
    ids = [x.user_id for x in s]
    assert 1 not in ids and 2 not in ids and 6 not in ids and 3 not in ids and 4 not in ids
    assert ids[0] == 5


def test_cold_start_user_gets_popular_users_and_k_zero_is_empty():
    g = make_graph(5, [(2, 3), (2, 4), (2, 5), (3, 4)])
    s = suggest_people(g, 1, 2)
    assert [x.user_id for x in s] == [2, 3]  # highest degree first
    assert suggest_people(g, 1, 0) == []


def test_suggestions_deterministic():
    rng = random.Random(1)
    edges = [(a, b) for a, b in itertools.combinations(range(1, 21), 2) if rng.random() < 0.2]
    g = make_graph(20, edges)
    assert suggest_people(g, 1, 5) == suggest_people(g, 1, 5)
