import { useSearchParams } from "react-router-dom";

import { RelationActions } from "../components/RelationActions";
import { EmptyState, QueryView } from "../components/state";
import { UserRow } from "../components/UserRow";
import { useQuery } from "../hooks/useApi";
import { search } from "../lib/api";

export default function SearchPage() {
  const [params] = useSearchParams();
  const q = (params.get("q") ?? "").trim();
  const results = useQuery(`search:page:${q}`, (s) => search(q, 20, s), { enabled: q.length > 0 });
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold">{q ? `Results for “${q}”` : "Search"}</h1>
      {!q ? (
        <EmptyState title="Search for a student">Type a name or username in the search box. Prefixes work: “ra” finds Ravi and Rao.</EmptyState>
      ) : (
        <QueryView query={results} label="Searching">
          {(hits) => hits.length === 0
            ? <EmptyState title="No students match that">Check the spelling, or try just the first few letters.</EmptyState>
            : <ul className="space-y-2">{hits.map((h) => (
                <UserRow key={h.user.user_id} user={h.user}><RelationActions userId={h.user.user_id} relation={h.relation} /></UserRow>
              ))}</ul>}
        </QueryView>
      )}
    </div>
  );
}
