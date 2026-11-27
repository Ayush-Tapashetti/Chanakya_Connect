import { Link } from "react-router-dom";
import type { ReactNode } from "react";

import { yearLabel } from "../lib/format";
import type { UserSummary } from "../types/api";
import { Avatar } from "./ui/Avatar";

/** One person in a list: avatar, name (links to the profile), programme, and actions on the right. */
export function UserRow({ user, children }: { user: UserSummary; children?: ReactNode }) {
  return (
    <li className="flex flex-wrap items-center gap-3 rounded-card border border-line bg-surface px-4 py-3">
      <Avatar name={user.name} userId={user.user_id} />
      <div className="min-w-0 flex-1">
        <p className="truncate">
          <Link to={`/u/${user.user_id}`} className="font-display font-semibold hover:underline">{user.name}</Link>
          <span className="ml-1.5 text-sm text-muted">@{user.username}</span>
        </p>
        <p className="truncate text-sm text-muted">{user.programme}, {yearLabel(user.year)}</p>
      </div>
      {children}
    </li>
  );
}
