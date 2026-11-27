import { useState } from "react";
import { Link } from "react-router-dom";

import { RelationActions } from "../components/RelationActions";
import { EmptyState, QueryView } from "../components/state";
import { UserRow } from "../components/UserRow";
import { Button } from "../components/ui/Button";
import { useQuery } from "../hooks/useApi";
import { incomingRequests, listConnections, outgoingRequests } from "../lib/api";
import { cn } from "../lib/cn";
import { timeAgo } from "../lib/format";

function Connections() {
  const q = useQuery("connections", (s) => listConnections(s), { refetchInterval: 20_000 });
  return (
    <QueryView query={q} label="Loading your connections">
      {(list) => list.length === 0 ? (
        <EmptyState title="No connections yet" action={<Link to="/discover"><Button>Find people you may know</Button></Link>}>
          Send a request to someone and they will appear here once they accept.
        </EmptyState>
      ) : (
        <ul className="space-y-2">
          {list.map((u) => <UserRow key={u.user_id} user={u}><RelationActions userId={u.user_id} relation="connected" /></UserRow>)}
        </ul>
      )}
    </QueryView>
  );
}

function Requests() {
  const incoming = useQuery("requests:in", (s) => incomingRequests(s), { refetchInterval: 15_000 });
  const outgoing = useQuery("requests:out", (s) => outgoingRequests(s), { refetchInterval: 15_000 });
  return (
    <div className="space-y-8">
      <section aria-labelledby="in-title" className="space-y-2">
        <h2 id="in-title" className="text-lg font-semibold">Waiting for your answer</h2>
        <QueryView query={incoming}>
          {(list) => list.length === 0 ? <p className="text-muted">No requests waiting. Oldest requests are listed first.</p> : (
            <ul className="space-y-2">
              {list.map((r) => (
                <UserRow key={r.user.user_id} user={r.user}>
                  <span className="text-sm text-muted">{timeAgo(r.created_at)}</span>
                  <RelationActions userId={r.user.user_id} relation="pending_in" />
                </UserRow>
              ))}
            </ul>
          )}
        </QueryView>
      </section>
      <section aria-labelledby="out-title" className="space-y-2">
        <h2 id="out-title" className="text-lg font-semibold">Requests you sent</h2>
        <QueryView query={outgoing}>
          {(list) => list.length === 0 ? <p className="text-muted">You have no requests waiting for an answer.</p> : (
            <ul className="space-y-2">
              {list.map((u) => <UserRow key={u.user_id} user={u}><RelationActions userId={u.user_id} relation="pending_out" /></UserRow>)}
            </ul>
          )}
        </QueryView>
      </section>
    </div>
  );
}

export default function NetworkPage() {
  const [tab, setTab] = useState<"connections" | "requests">("connections");
  const incoming = useQuery("requests:in", (s) => incomingRequests(s), { refetchInterval: 15_000 });
  const waiting = incoming.data?.length ?? 0;
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold">Your network</h1>
      <div role="tablist" aria-label="Network" className="flex gap-1 border-b border-line">
        {([["connections", "Connections"], ["requests", "Requests"]] as const).map(([id, label]) => (
          <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
                  className={cn("-mb-px flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm font-medium",
                    tab === id ? "border-primary text-primary" : "border-transparent text-muted hover:text-ink")}>
            {label}
            {id === "requests" && waiting > 0 && <span className="rounded-full bg-amber px-1.5 text-xs font-semibold text-white">{waiting}</span>}
          </button>
        ))}
      </div>
      <div role="tabpanel">{tab === "connections" ? <Connections /> : <Requests />}</div>
    </div>
  );
}
