import { Link } from "react-router-dom";

import type { Suggestion } from "../types/api";
import { RelationActions } from "./RelationActions";
import { Avatar } from "./ui/Avatar";

/** One "people you may know" entry with the numbers behind its rank. */
export function SuggestionCard({ s }: { s: Suggestion }) {
  const popular = s.mutual_count === 0;
  const names = s.mutual.map((m) => m.name.split(" ")[0] ?? m.name).join(", ");
  return (
    <li className="rounded-card border border-line bg-surface p-4">
      <div className="flex flex-wrap items-start gap-3">
        <Avatar name={s.user.name} userId={s.user.user_id} />
        <div className="min-w-0 flex-1">
          <Link to={`/u/${s.user.user_id}`} className="font-display font-semibold hover:underline">{s.user.name}</Link>
          <p className="text-sm text-muted">{s.user.programme}, Year {s.user.year}</p>
          {popular ? (
            <p className="mt-2 text-sm">Well connected on campus. You share no connections yet.</p>
          ) : (
            <div className="mt-2 space-y-1.5">
              <p className="text-sm">{s.mutual_count} mutual: <span className="font-medium">{names}</span></p>
              <div className="flex items-center gap-2" title="Share of people in either circle that you both know">
                <div className="h-1.5 w-28 overflow-hidden rounded-full bg-slate-soft" role="img"
                     aria-label={`Similarity ${Math.round(s.jaccard * 100)} percent`}>
                  <div className="h-full rounded-full bg-primary" style={{ width: `${Math.round(s.jaccard * 100)}%` }} />
                </div>
                <p className="text-sm text-muted">
                  {s.mutual_count} shared of {s.union_size} in either circle = {s.jaccard.toFixed(2)}
                </p>
              </div>
            </div>
          )}
        </div>
        <RelationActions userId={s.user.user_id} relation="none" />
      </div>
    </li>
  );
}
