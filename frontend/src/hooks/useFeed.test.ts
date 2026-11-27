import { describe, expect, it } from "vitest";

import type { FeedPage, Post } from "../types/api";
import { appendOlder, mergeFirstPage } from "./useFeed";

const author = { user_id: 1, username: "a", name: "A", programme: "P", year: 1 };
const post = (id: number): Post => ({ post_id: id, author, body: `p${id}`, created_at: id * 10 });
const page = (ids: number[], more: boolean): FeedPage => ({
  posts: ids.map(post),
  next_cursor: more ? { created_at: (ids[ids.length - 1] ?? 0) * 10, post_id: ids[ids.length - 1] ?? 0 } : null,
});
const ids = (ps: Post[]): number[] => ps.map((p) => p.post_id);

describe("feed merging", () => {
  it("replaces everything when the first page is the whole feed", () => {
    expect(ids(mergeFirstPage([post(9), post(5)], page([8, 7], false)))).toEqual([8, 7]);
  });

  it("keeps older pages and adds new posts on top without a gap", () => {
    // seen: 10..6 (page 1 = 10,9,8 plus older 7,6); a new post 11 arrives -> window 11,10,9
    const merged = mergeFirstPage([post(10), post(9), post(8), post(7), post(6)], page([11, 10, 9], true));
    expect(ids(merged)).toEqual([11, 10, 9, 8, 7, 6]); // 8 slid out of the window but is kept
  });

  it("drops a post inside the refreshed window that the server no longer returns", () => {
    // post 9 was deleted: window is 10,8,7 ; 9 is newer than the window's end so it must go
    const merged = mergeFirstPage([post(10), post(9), post(8), post(7), post(6)], page([10, 8, 7], true));
    expect(ids(merged)).toEqual([10, 8, 7, 6]);
  });

  it("appendOlder skips duplicates", () => {
    expect(ids(appendOlder([post(5), post(4)], [post(4), post(3)]))).toEqual([5, 4, 3]);
  });
});
