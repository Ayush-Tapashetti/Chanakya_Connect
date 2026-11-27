import { WifiOff } from "lucide-react";
import { useSyncExternalStore } from "react";

import { useQuery } from "../hooks/useApi";
import { health, NetworkError } from "../lib/api";
import { Alert } from "./ui/Alert";
import { Button } from "./ui/Button";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

/** Tells the user when the browser is offline or the server cannot be reached. */
export function StatusBanner() {
  const online = useSyncExternalStore(subscribe, () => navigator.onLine, () => true);
  const ping = useQuery("health", (signal) => health(signal), { refetchInterval: 15_000 });

  if (!online) {
    return (
      <div className="mx-auto max-w-5xl px-4 pt-3">
        <Alert tone="warning"><span className="inline-flex items-center gap-1.5"><WifiOff className="size-4" aria-hidden />You are offline. Changes will not be saved until you reconnect.</span></Alert>
      </div>
    );
  }
  if (ping.error instanceof NetworkError) {
    return (
      <div className="mx-auto max-w-5xl px-4 pt-3">
        <Alert tone="danger" live="alert"
               action={<Button size="sm" variant="secondary" onClick={ping.refetch}>Retry now</Button>}>
          Cannot reach the server. The page keeps retrying; recent changes may not be saved.
        </Alert>
      </div>
    );
  }
  return null;
}
