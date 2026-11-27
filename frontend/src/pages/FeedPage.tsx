import { RefreshCw } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { PostCard } from "../components/PostCard";
import { PostComposer } from "../components/PostComposer";
import { SuggestionCard } from "../components/SuggestionCard";
import { EmptyState, ErrorState, LoadingState, QueryView } from "../components/state";
import { Button } from "../components/ui/Button";
import { useQuery } from "../hooks/useApi";
import { useFeed } from "../hooks/useFeed";
import { getSuggestions, myPosts } from "../lib/api";
import { cn } from "../lib/cn";

function HomeFeed() {
  const feed = useFeed();
  if (feed.query.data === undefined) {
    return feed.query.error ? <ErrorState error={feed.query.error} onRetry={feed.query.refetch} /> : <LoadingState label="Loading your feed" />;
  }
  if (feed.posts.length === 0) {
    return (
      <EmptyState title="Nothing here yet" action={<Link to="/discover"><Button>Find people to connect with</Button></Link>}>
        Posts from your connections appear here, newest first. Connect with a few people to fill your feed.
      </EmptyState>
    );
  }
  return (
    <div className="space-y-3">
      {feed.query.error && <ErrorState error={feed.query.error} onRetry={feed.query.refetch} />}
      <ul className="space-y-3">{feed.posts.map((p) => <li key={p.post_id}><PostCard post={p} /></li>)}</ul>
      {feed.loadError && <ErrorState error={feed.loadError} onRetry={feed.loadMore} />}
      {feed.hasMore && (
        <div className="flex justify-center">
          <Button variant="secondary" pending={feed.loadingMore} onClick={feed.loadMore}>Load older posts</Button>
        </div>
      )}
      {!feed.hasMore && <p className="py-2 text-center text-sm text-muted">You have reached the beginning of your feed.</p>}
    </div>
  );
}

function MyPosts() {
  const posts = useQuery("posts:mine", (s) => myPosts(s));
  return (
    <QueryView query={posts} label="Loading your posts">
      {(list) => list.length === 0
        ? <EmptyState title="You have not posted yet">Share a project or technical idea above and it will show up here.</EmptyState>
        : <ul className="space-y-3">{list.map((p) => <li key={p.post_id}><PostCard post={p} canDelete /></li>)}</ul>}
    </QueryView>
  );
}

function SuggestionsRail() {
  const q = useQuery("suggestions:rail", (s) => getSuggestions(3, s), { refetchInterval: 30_000 });
  return (
    <aside aria-labelledby="rail-title" className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 id="rail-title" className="text-lg font-semibold">People you may know</h2>
        <Link to="/discover" className="text-sm font-medium text-primary hover:underline">See all</Link>
      </div>
      <QueryView query={q}>
        {(list) => list.length === 0
          ? <p className="text-sm text-muted">No suggestions yet.</p>
          : <ul className="space-y-3">{list.map((s) => <SuggestionCard key={s.user.user_id} s={s} />)}</ul>}
      </QueryView>
    </aside>
  );
}

export default function FeedPage() {
  const [tab, setTab] = useState<"feed" | "mine">("feed");
  const tabs = [["feed", "Home feed"], ["mine", "My posts"]] as const;
  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_20rem]">
      <div className="space-y-4">
        <h1 className="sr-only">Home</h1>
        <PostComposer />
        <div role="tablist" aria-label="Posts" className="flex items-center gap-1 border-b border-line">
          {tabs.map(([id, label]) => (
            <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
                    className={cn("-mb-px border-b-2 px-3 py-2 text-sm font-medium",
                      tab === id ? "border-primary text-primary" : "border-transparent text-muted hover:text-ink")}>
              {label}
            </button>
          ))}
          <span className="ml-auto inline-flex items-center gap-1 pb-1 text-xs text-muted">
            <RefreshCw className="size-3" aria-hidden /> Updates automatically
          </span>
        </div>
        <div role="tabpanel">{tab === "feed" ? <HomeFeed /> : <MyPosts />}</div>
      </div>
      <SuggestionsRail />
    </div>
  );
}
