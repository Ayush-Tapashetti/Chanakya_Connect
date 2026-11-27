import { SuggestionCard } from "../components/SuggestionCard";
import { EmptyState, QueryView } from "../components/state";
import { useQuery } from "../hooks/useApi";
import { getSuggestions } from "../lib/api";

export default function DiscoverPage() {
  const q = useQuery("suggestions:page", (s) => getSuggestions(15, s), { refetchInterval: 30_000 });
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div>
        <h1 className="text-2xl font-semibold">People you may know</h1>
        <p className="text-muted">Ranked by how much your circles overlap.</p>
      </div>
      <details className="rounded-card border border-line bg-surface p-4 text-sm">
        <summary className="cursor-pointer font-medium">How is this ranked?</summary>
        <div className="mt-2 space-y-2 text-muted">
          <p>
            For each person you are not connected to, we compare your circle of connections with theirs.
            The score is the number of people you both know divided by the number of people in either circle
            (the Jaccard coefficient), from 0 to 1.
          </p>
          <p>Ties go to the person with more mutual connections, then to the older account. Someone with no overlap only appears when there are too few matches, labelled as well connected.</p>
        </div>
      </details>
      <QueryView query={q} label="Finding people">
        {(list) => list.length === 0
          ? <EmptyState title="No one to suggest right now">You are already connected with, or waiting on, everyone else.</EmptyState>
          : <ul className="space-y-3">{list.map((s) => <SuggestionCard key={s.user.user_id} s={s} />)}</ul>}
      </QueryView>
    </div>
  );
}
