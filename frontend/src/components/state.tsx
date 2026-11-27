/** The same loading / empty / error handling for every page. */
import { LoaderCircle, RefreshCw } from "lucide-react";
import type { ReactNode } from "react";

import { ApiError, NetworkError } from "../lib/api";
import type { QueryResult } from "../hooks/useApi";
import { Alert } from "./ui/Alert";
import { Button } from "./ui/Button";

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center justify-center gap-2 py-12 text-muted">
      <LoaderCircle className="size-5 animate-spin" aria-hidden />
      <span>{label}…</span>
    </div>
  );
}

export function EmptyState({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="rounded-card border border-dashed border-line bg-surface/70 px-6 py-10 text-center">
      <p className="font-display text-lg font-semibold">{title}</p>
      {children && <p className="mx-auto mt-1 max-w-md text-muted">{children}</p>}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}

/** Explains what went wrong in plain words; offers a retry when one makes sense. */
export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  const unreachable = error instanceof NetworkError;
  const title = unreachable ? "Cannot reach the server" : error instanceof ApiError ? "The server refused this" : "Something went wrong";
  return (
    <Alert tone="danger" live="alert"
           action={onRetry && <Button size="sm" variant="secondary" icon={<RefreshCw className="size-3.5" aria-hidden />} onClick={onRetry}>Try again</Button>}>
      <p className="font-medium">{title}</p>
      <p>{error.message}</p>
    </Alert>
  );
}

/** Loading until data arrives; the error state only if there is nothing to show. */
export function QueryView<T>({ query, children, label }: {
  query: QueryResult<T>; children: (data: T) => ReactNode; label?: string;
}) {
  if (query.data !== undefined) return <>{children(query.data)}</>;
  if (query.error) return <ErrorState error={query.error} onRetry={query.refetch} />;
  return <LoadingState {...(label ? { label } : {})} />;
}
