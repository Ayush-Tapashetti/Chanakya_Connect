"""Posts and the home feed (k-way merge with a heap)."""
from __future__ import annotations

import bisect
import heapq
from collections.abc import Sequence

from core.errors import NotPostAuthor, UnknownPost
from core.graph import SocialGraph
from core.models import Post

_EMPTY: tuple[Post, ...] = ()


def _key(p: Post) -> tuple[int, int]:
    """Total order on posts: time, then id (ids only ever increase)."""
    return (p.created_at, p.post_id)


class PostStore:
    """Posts indexed by id (hash table) and by author (list, oldest -> newest)."""

    def __init__(self) -> None:
        self._by_id: dict[int, Post] = {}
        self._by_author: dict[int, list[Post]] = {}

    def add(self, author_id: int, body: str, now: int, post_id: int) -> Post:
        """Append a post. New posts are always the newest, so append is O(1)."""
        if post_id in self._by_id:
            raise ValueError(f"post id {post_id} already exists")
        post = Post(post_id, author_id, body, now)
        posts = self._by_author.setdefault(author_id, [])
        if posts and _key(posts[-1]) >= _key(post):
            raise ValueError("posts must be added in increasing time order")
        posts.append(post)
        self._by_id[post_id] = post
        return post

    def get(self, post_id: int) -> Post:
        try:
            return self._by_id[post_id]
        except KeyError:
            raise UnknownPost("No such post.") from None

    def delete(self, requester_id: int, post_id: int) -> Post:
        """Delete own post. Binary search finds it, list deletion shifts the tail."""
        post = self.get(post_id)
        if post.author_id != requester_id:
            raise NotPostAuthor("You can only delete your own posts.")
        posts = self._by_author[post.author_id]
        index = bisect.bisect_left(posts, _key(post), key=_key)
        del posts[index]
        if not posts:
            del self._by_author[post.author_id]
        del self._by_id[post_id]
        return post

    def posts_of(self, author_id: int) -> Sequence[Post]:
        """Read-only view, oldest -> newest."""
        return self._by_author.get(author_id, _EMPTY)

    def by_author(self, author_id: int) -> list[Post]:
        """Newest first (for the 'my posts' page)."""
        return list(reversed(self.posts_of(author_id)))

    def snapshot(self) -> tuple[Post, ...]:
        return tuple(sorted(self._by_id.values(), key=lambda p: p.post_id))


def build_feed(
    graph: SocialGraph,
    store: PostStore,
    u: int,
    limit: int,
    before: tuple[int, int] | None = None,
) -> list[Post]:
    """Newest-first posts from u's connections, via a k-way heap merge.

    Each connection's posts are already sorted. The heap holds ONE cursor per
    connection (pointing at that person's newest unseen post); popping the
    smallest key (= newest post, we store negatives because heapq is a min-heap)
    and pushing the same author's next-older post yields a globally sorted stream.
    Time O(K + L log K) for K connections and L posts returned.
    `before` = (created_at, post_id) of the last post already shown ("load more").
    """
    heap: list[tuple[int, int, int, int]] = []  # (-created_at, -post_id, author, index)
    for friend in graph.neighbors(u):
        posts = store.posts_of(friend)
        if before is None:
            idx = len(posts) - 1
        else:  # last post strictly older than the cursor
            idx = bisect.bisect_left(posts, before, key=_key) - 1
        if idx >= 0:
            p = posts[idx]
            heap.append((-p.created_at, -p.post_id, friend, idx))
    heapq.heapify(heap)  # O(K)

    feed: list[Post] = []
    while heap and len(feed) < limit:
        _, _, author, idx = heapq.heappop(heap)
        posts = store.posts_of(author)
        feed.append(posts[idx])
        if idx > 0:
            nxt = posts[idx - 1]
            heapq.heappush(heap, (-nxt.created_at, -nxt.post_id, author, idx - 1))
    return feed
