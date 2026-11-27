/**
 * Small data hooks (no library): useQuery for reads, useMutation for writes.
 *
 * Keeping the screen current ("dynamic updates") works three ways:
 *  1. refetchInterval polls while the tab is visible, backing off when the server fails;
 *  2. coming back to the tab refetches immediately;
 *  3. after a change, `invalidate("requests", ...)` refetches every mounted query whose
 *     key starts with that prefix, so related screens update at once.
 */
import { useCallback, useEffect, useRef, useState } from "react";

import { isAbortError } from "../lib/api";

export type Status = "idle" | "loading" | "success" | "error";

const listeners = new Map<string, Set<() => void>>();

function addListener(key: string, fn: () => void): () => void {
  const set = listeners.get(key) ?? new Set<() => void>();
  set.add(fn);
  listeners.set(key, set);
  return () => {
    set.delete(fn);
    if (set.size === 0) listeners.delete(key);
  };
}

/** Refetch every mounted query whose key equals a prefix or starts with "prefix:". */
export function invalidate(...prefixes: string[]): void {
  for (const [key, fns] of [...listeners]) {
    if (prefixes.some((p) => key === p || key.startsWith(`${p}:`))) fns.forEach((fn) => fn());
  }
}

/** Run `fn` whenever a matching `invalidate` happens (not on polling). Returns unsubscribe. */
export const onInvalidate = addListener;

/** Everything a change to the network can make stale. */
export function invalidateNetwork(): void {
  invalidate("requests", "connections", "mutual", "path", "suggestions", "profile", "search", "feed");
}

interface QueryState<T> {
  key: string;
  status: Status;
  data: T | undefined;
  error: Error | null;
}

export interface QueryResult<T> {
  data: T | undefined;
  error: Error | null;
  status: Status;
  isFetching: boolean;
  refetch: () => void;
}

export interface QueryOptions {
  enabled?: boolean;
  /** Poll every N ms while the tab is visible (doubles after failures, up to 16x). */
  refetchInterval?: number;
}

export function useQuery<T>(
  key: string,
  fetcher: (signal: AbortSignal) => Promise<T>,
  { enabled = true, refetchInterval }: QueryOptions = {},
): QueryResult<T> {
  const [state, setState] = useState<QueryState<T>>({
    key, status: enabled ? "loading" : "idle", data: undefined, error: null,
  });
  const [isFetching, setIsFetching] = useState(false);
  const fetcherRef = useRef(fetcher);
  const controllerRef = useRef<AbortController | null>(null);
  useEffect(() => {
    fetcherRef.current = fetcher;
  });

  /** Returns false only when the request failed (used for back-off). */
  const run = useCallback(async (): Promise<boolean> => {
    controllerRef.current?.abort(); // newest request wins
    const controller = new AbortController();
    controllerRef.current = controller;
    setIsFetching(true);
    try {
      const data = await fetcherRef.current(controller.signal);
      if (controller.signal.aborted) return true;
      setState({ key, status: "success", data, error: null });
      return true;
    } catch (e) {
      if (isAbortError(e) || controller.signal.aborted) return true;
      const error = e instanceof Error ? e : new Error(String(e));
      // keep old data on a failed refresh so the screen does not blank out
      setState((prev) => ({
        key, status: "error", data: prev.key === key ? prev.data : undefined, error,
      }));
      return false;
    } finally {
      if (controllerRef.current === controller) setIsFetching(false);
    }
  }, [key]);

  // load on mount and whenever the key changes; cancel on unmount
  useEffect(() => {
    if (!enabled) return;
    void run();
    return () => controllerRef.current?.abort();
  }, [enabled, run]);

  // refetch when a related change calls invalidate()
  useEffect(() => addListener(key, () => void run()), [key, run]);

  // refetch when the user returns to the tab
  useEffect(() => {
    if (!enabled) return;
    const onVisible = (): void => {
      if (!document.hidden) void run();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, [enabled, run]);

  // polling with back-off
  useEffect(() => {
    if (!enabled || !refetchInterval) return;
    let timer: ReturnType<typeof setTimeout>;
    let failures = 0;
    let stopped = false;
    const schedule = (): void => {
      timer = setTimeout(() => void tick(), refetchInterval * 2 ** failures);
    };
    const tick = async (): Promise<void> => {
      if (!document.hidden) failures = (await run()) ? 0 : Math.min(failures + 1, 4);
      if (!stopped) schedule();
    };
    schedule();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [enabled, refetchInterval, run]);

  // never show data that belongs to a previous key
  const current: QueryState<T> =
    state.key === key
      ? state
      : { key, status: enabled ? "loading" : "idle", data: undefined, error: null };
  return {
    data: current.data, error: current.error, status: current.status, isFetching,
    refetch: () => void run(),
  };
}

export type MutationResult<R> = { ok: true; data: R } | { ok: false; error: Error };

export interface Mutation<A, R> {
  mutate: (args: A) => Promise<MutationResult<R>>;
  isPending: boolean;
  error: Error | null;
  reset: () => void;
}

export function useMutation<A, R>(fn: (args: A) => Promise<R>): Mutation<A, R> {
  const [isPending, setIsPending] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const fnRef = useRef(fn);
  const pendingRef = useRef(false);
  const mountedRef = useRef(true);
  useEffect(() => {
    fnRef.current = fn;
  });
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const mutate = useCallback(async (args: A): Promise<MutationResult<R>> => {
    if (pendingRef.current) {
      return { ok: false, error: new Error("Already in progress.") }; // blocks double submit
    }
    pendingRef.current = true;
    setIsPending(true);
    setError(null);
    try {
      return { ok: true, data: await fnRef.current(args) };
    } catch (e) {
      const err = e instanceof Error ? e : new Error(String(e));
      if (mountedRef.current) setError(err);
      return { ok: false, error: err };
    } finally {
      pendingRef.current = false;
      if (mountedRef.current) setIsPending(false);
    }
  }, []);

  return { mutate, isPending, error, reset: () => setError(null) };
}
