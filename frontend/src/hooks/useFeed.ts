/**
 * The home feed as a live list.
 *
 * The first page is polled, so new posts appear on their own. Older pages are loaded on
 * demand. All posts seen so far are kept in one list, and each refresh is merged in
 * with `mergeFirstPage`, which guarantees (a) no gap between the live first page and the
 * older pages already loaded, and (b) posts that were deleted, or whose author is no
 * longer a connection, disappear from the part of the list the server just re-checked.
 */
import { useCallback, useEffect, useState } from "react";

import { getFeed } from "../lib/api";
import type { FeedPage, Post } from "../types/api";
import { invalidate, onInvalidate, useMutation, useQuery } from "./useApi";

export const PAGE_SIZE = 15;

/** Newest-first order key; mirrors the server's (created_at, post_id) ordering. */
const isOlder = (a: Post, b: Post): boolean =>
  a.created_at < b.created_at || (a.created_at === b.created_at && a.post_id < b.post_id);

/** Combine the list seen so far with a freshly fetched first page. */
export function mergeFirstPage(seen: Post[], page: FeedPage): Post[] {
  const last = page.posts[page.posts.length - 1];
  if (page.next_cursor === null || !last) return page.posts; // the page IS the whole feed
  const inPage = new Set(page.posts.map((p) => p.post_id));
  // posts older than this page's window are still valid; anything newer was re-checked
  const older = seen.filter((p) => !inPage.has(p.post_id) && isOlder(p, last));
  return [...page.posts, ...older];
}

/** Add an older page, skipping posts already present. */
export function appendOlder(seen: Post[], older: Post[]): Post[] {
  const have = new Set(seen.map((p) => p.post_id));
  return [...seen, ...older.filter((p) => !have.has(p.post_id))];
}

export function useFeed() {
  const first = useQuery("feed", (signal) => getFeed(PAGE_SIZE, undefined, signal), {
    refetchInterval: 20_000,
  });
  const [seen, setSeen] = useState<Post[]>([]);
  const [reachedEnd, setReachedEnd] = useState(false);

  useEffect(() => {
    if (first.data) setSeen((prev) => mergeFirstPage(prev, first.data as FeedPage));
  }, [first.data]);

  // after a network change (e.g. a connection was removed) start from what the server says now
  useEffect(
    () => onInvalidate("feed:seen", () => { setSeen([]); setReachedEnd(false); }),
    [],
  );

  const loader = useMutation(async () => {
    const oldest = seen[seen.length - 1];
    if (!oldest) return;
    const page = await getFeed(PAGE_SIZE, { created_at: oldest.created_at, post_id: oldest.post_id });
    setSeen((prev) => appendOlder(prev, page.posts));
    if (page.next_cursor === null) setReachedEnd(true);
  });

  const loadMore = useCallback(() => void loader.mutate(undefined), [loader]);
  const hasMore = first.data?.next_cursor != null && !reachedEnd;
  return {
    posts: seen, hasMore, loadMore, loadingMore: loader.isPending, loadError: loader.error,
    query: first,
    refresh: () => invalidate("feed"),
  };
}
