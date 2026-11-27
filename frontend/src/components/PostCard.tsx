import { Trash2 } from "lucide-react";
import { Link } from "react-router-dom";

import { invalidate, useMutation } from "../hooks/useApi";
import { deletePost } from "../lib/api";
import { timeAgo } from "../lib/format";
import type { Post } from "../types/api";
import { ConfirmButton } from "./ConfirmButton";
import { Avatar } from "./ui/Avatar";

export function PostCard({ post, canDelete = false }: { post: Post; canDelete?: boolean }) {
  const remove = useMutation(() => deletePost(post.post_id));

  async function onDelete(): Promise<void> {
    const res = await remove.mutate(undefined);
    if (res.ok) invalidate("posts", "feed");
  }

  return (
    <article className="rounded-card border border-line bg-surface p-4">
      <header className="flex items-center gap-3">
        <Avatar name={post.author.name} userId={post.author.user_id} />
        <div className="min-w-0 flex-1">
          <Link to={`/u/${post.author.user_id}`} className="font-display font-semibold hover:underline">{post.author.name}</Link>
          <p className="text-sm text-muted">{post.author.programme}</p>
        </div>
        <time dateTime={new Date(post.created_at).toISOString()} className="shrink-0 text-sm text-muted">
          {timeAgo(post.created_at)}
        </time>
      </header>
      <p className="mt-3 whitespace-pre-wrap break-words leading-relaxed">{post.body}</p>
      {canDelete && (
        <footer className="mt-3 flex items-center justify-end gap-2">
          {remove.error && <span role="alert" className="text-sm text-danger">{remove.error.message}</span>}
          <ConfirmButton label="Delete" question="Delete this post?" pending={remove.isPending}
                         icon={<Trash2 className="size-4" aria-hidden />} onConfirm={() => void onDelete()} />
        </footer>
      )}
    </article>
  );
}
