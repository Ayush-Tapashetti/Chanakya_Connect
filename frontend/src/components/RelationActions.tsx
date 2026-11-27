import { Check, UserPlus, X } from "lucide-react";
import { useState } from "react";

import { invalidateNetwork, useMutation } from "../hooks/useApi";
import * as api from "../lib/api";
import type { Relation } from "../types/api";
import { ConfirmButton } from "./ConfirmButton";
import { Badge } from "./ui/Badge";
import { Button } from "./ui/Button";

type Action = "send" | "accept" | "reject" | "cancel" | "remove";

async function perform(action: Action, userId: number): Promise<Relation> {
  switch (action) {
    case "send": return (await api.sendRequest(userId)).relation;
    case "accept": return (await api.acceptRequest(userId)).relation;
    case "reject": return (await api.rejectRequest(userId)).relation;
    case "cancel": await api.cancelRequest(userId); return "none";
    case "remove": await api.removeConnection(userId); return "none";
  }
}

/**
 * The right buttons for how you are related to this person (Connect, Cancel, Accept,
 * Decline, Remove). The new state shows immediately from the server's reply, and every
 * list that depends on the network is refetched in the background.
 */
export function RelationActions({ userId, relation }: { userId: number; relation: Relation }) {
  const [override, setOverride] = useState<{ from: Relation; to: Relation } | null>(null);
  const [lastAction, setLastAction] = useState<Action | null>(null);
  const mutation = useMutation((action: Action) => perform(action, userId));

  // once the parent catches up with fresh data, its value wins again
  const current = override && override.from === relation ? override.to : relation;

  async function run(action: Action): Promise<void> {
    setLastAction(action);
    const res = await mutation.mutate(action);
    if (res.ok) {
      setOverride({ from: relation, to: res.data });
      invalidateNetwork();
    }
  }
  const busy = (a: Action): boolean => mutation.isPending && lastAction === a;

  return (
    <div className="flex flex-col items-end gap-1">
      <div className="flex flex-wrap items-center justify-end gap-1.5">
        {current === "none" && (
          <Button size="sm" icon={<UserPlus className="size-4" aria-hidden />} pending={busy("send")}
                  disabled={mutation.isPending} onClick={() => void run("send")}>Connect</Button>
        )}
        {current === "pending_out" && (
          <>
            <Badge tone="amber">Request sent</Badge>
            <Button size="sm" variant="ghost" pending={busy("cancel")} disabled={mutation.isPending}
                    onClick={() => void run("cancel")}>Cancel request</Button>
          </>
        )}
        {current === "pending_in" && (
          <>
            <Button size="sm" icon={<Check className="size-4" aria-hidden />} pending={busy("accept")}
                    disabled={mutation.isPending} onClick={() => void run("accept")}>Accept</Button>
            <Button size="sm" variant="secondary" icon={<X className="size-4" aria-hidden />} pending={busy("reject")}
                    disabled={mutation.isPending} onClick={() => void run("reject")}>Decline</Button>
          </>
        )}
        {current === "connected" && (
          <>
            <Badge tone="teal">Connected</Badge>
            <ConfirmButton label="Remove" question="Remove this connection?" pending={busy("remove")}
                           onConfirm={() => void run("remove")} />
          </>
        )}
      </div>
      {mutation.error && <p role="alert" className="text-sm text-danger">{mutation.error.message}</p>}
    </div>
  );
}
