import { Fragment } from "react";
import { Link } from "react-router-dom";

import type { ConnectionPath, UserSummary } from "../types/api";
import { Avatar } from "./ui/Avatar";

function Node({ user, you }: { user: UserSummary; you: boolean }) {
  const first = user.name.split(" ")[0] ?? user.name;
  const body = (
    <span className="flex w-20 flex-col items-center gap-1 text-center">
      <Avatar name={user.name} userId={user.user_id} size="md" />
      <span className="w-full truncate text-sm font-medium">{you ? "You" : first}</span>
    </span>
  );
  return you ? body : <Link to={`/u/${user.user_id}`} className="rounded-control hover:bg-slate-soft">{body}</Link>;
}

/** The shortest chain of introductions between you and someone, drawn as a path. */
export function ChainView({ path }: { path: ConnectionPath }) {
  if (path.degree === null || !path.chain) {
    return <p className="text-muted">No chain of introductions links you yet. Connect with someone who knows them.</p>;
  }
  const hops = path.degree;
  const summary = hops === 1 ? "Direct connection" : `${path.label} degree connection`;
  const names = path.chain.map((u, i) => (i === 0 ? "You" : u.name)).join(", then ");
  return (
    <div>
      <p className="font-display text-2xl font-semibold">{summary}</p>
      <p className="text-sm text-muted">
        {hops === 1 ? "You are connected directly." : `Shortest chain: ${hops} introductions.`}
      </p>
      <ol aria-label={`Chain of introductions: ${names}`} className="mt-4 flex flex-wrap items-center gap-y-3">
        {path.chain.map((u, i) => (
          <Fragment key={u.user_id}>
            {i > 0 && <li aria-hidden className="mx-1 h-0.5 w-6 rounded bg-primary/40 sm:w-10" />}
            <li><Node user={u} you={i === 0} /></li>
          </Fragment>
        ))}
      </ol>
    </div>
  );
}
