import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ApiError, NetworkError } from "../lib/api";
import { invalidate, useMutation, useQuery } from "./useApi";

describe("useQuery", () => {
  it("loads data then reports success", async () => {
    const { result } = renderHook(() => useQuery("t:load", () => Promise.resolve(42)));
    expect(result.current.status).toBe("loading");
    await waitFor(() => expect(result.current.status).toBe("success"));
    expect(result.current.data).toBe(42);
  });

  it("reports errors and keeps old data when a refresh fails", async () => {
    const fetcher = vi.fn<() => Promise<number>>()
      .mockResolvedValueOnce(1)
      .mockRejectedValueOnce(new NetworkError("down"));
    const { result } = renderHook(() => useQuery("t:err", fetcher));
    await waitFor(() => expect(result.current.data).toBe(1));
    act(() => result.current.refetch());
    await waitFor(() => expect(result.current.status).toBe("error"));
    expect(result.current.data).toBe(1); // screen does not blank out
    expect(result.current.error).toBeInstanceOf(NetworkError);
  });

  it("invalidate() refetches queries by key prefix", async () => {
    let n = 0;
    const { result } = renderHook(() => useQuery("requests:in", () => Promise.resolve(++n)));
    await waitFor(() => expect(result.current.data).toBe(1));
    act(() => invalidate("requests"));
    await waitFor(() => expect(result.current.data).toBe(2));
    act(() => invalidate("connections")); // unrelated prefix: no refetch
    await new Promise((r) => setTimeout(r, 20));
    expect(result.current.data).toBe(2);
  });

  it("does not show data from a previous key", async () => {
    const { result, rerender } = renderHook(({ id }) => useQuery(`profile:${id}`, () => Promise.resolve(id)),
      { initialProps: { id: 1 } });
    await waitFor(() => expect(result.current.data).toBe(1));
    rerender({ id: 2 });
    expect(result.current.data).toBeUndefined();
    await waitFor(() => expect(result.current.data).toBe(2));
  });

  it("cancels the in-flight request on unmount", async () => {
    let captured: AbortSignal | undefined;
    const { unmount } = renderHook(() =>
      useQuery("t:abort", (signal) => { captured = signal; return new Promise<number>(() => undefined); }));
    await waitFor(() => expect(captured).toBeDefined());
    unmount();
    expect(captured?.aborted).toBe(true);
  });

  it("polls on an interval", async () => {
    vi.useFakeTimers();
    const fetcher = vi.fn(() => Promise.resolve(1));
    renderHook(() => useQuery("t:poll", fetcher, { refetchInterval: 1000 }));
    await vi.advanceTimersByTimeAsync(10);
    expect(fetcher).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(2100);
    expect(fetcher.mock.calls.length).toBeGreaterThanOrEqual(3);
    vi.useRealTimers();
  });
});

describe("useMutation", () => {
  it("returns data, tracks pending, and exposes ApiError", async () => {
    const { result } = renderHook(() =>
      useMutation((fail: boolean) =>
        fail ? Promise.reject(new ApiError(409, "duplicate_request", "A request is already pending."))
             : Promise.resolve("done")));
    let ok: Awaited<ReturnType<typeof result.current.mutate>> | undefined;
    await act(async () => { ok = await result.current.mutate(false); });
    expect(ok).toEqual({ ok: true, data: "done" });
    await act(async () => { ok = await result.current.mutate(true); });
    expect(ok?.ok).toBe(false);
    expect(result.current.error).toBeInstanceOf(ApiError);
    act(() => result.current.reset());
    expect(result.current.error).toBeNull();
  });

  it("blocks double submit while pending", async () => {
    let release: () => void = () => undefined;
    const fn = vi.fn(() => new Promise<string>((resolve) => { release = () => resolve("x"); }));
    const { result } = renderHook(() => useMutation(fn));
    let first: Promise<unknown> = Promise.resolve();
    act(() => { first = result.current.mutate(undefined); });
    await waitFor(() => expect(result.current.isPending).toBe(true));
    const second = await result.current.mutate(undefined);
    expect(second.ok).toBe(false);
    expect(fn).toHaveBeenCalledTimes(1);
    await act(async () => { release(); await first; });
    expect(result.current.isPending).toBe(false);
  });
});
