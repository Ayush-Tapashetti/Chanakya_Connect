import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as api from "./api";
import { ApiError, NetworkError, REQUEST_TIMEOUT_MS, isAbortError, request, setUnauthorizedHandler } from "./api";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(body === null ? null : JSON.stringify(body), { status });
}

const fetchMock = vi.fn<typeof fetch>();

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  fetchMock.mockReset();
  vi.unstubAllGlobals();
  vi.useRealTimers();
  setUnauthorizedHandler(null);
});

describe("request", () => {
  it("parses a successful JSON response and sends cookies", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, { status: "ok" }));
    expect(await request("GET", "/health")).toEqual({ status: "ok" });
    const [url, init] = fetchMock.mock.calls[0] ?? [];
    expect(url).toBe("/api/health");
    expect(init?.credentials).toBe("include");
  });

  it("sends JSON bodies with a content type", async () => {
    fetchMock.mockResolvedValue(jsonResponse(201, { post_id: 1 }));
    await api.createPost("hello");
    const init = fetchMock.mock.calls[0]?.[1];
    expect(init?.method).toBe("POST");
    expect(init?.body).toBe(JSON.stringify({ body: "hello" }));
    expect(init?.headers).toEqual({ "Content-Type": "application/json" });
  });

  it("returns undefined for 204", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }));
    expect(await api.logout()).toBeUndefined();
  });

  it("turns an error envelope into ApiError with field errors", async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(422, {
        error: { code: "validation_error", message: "The request is not valid.",
                 details: [{ field: "year", message: "Field required" }] },
      }),
    );
    const err = await request("POST", "/auth/signup", {}).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    const apiErr = err as ApiError;
    expect([apiErr.status, apiErr.code]).toEqual([422, "validation_error"]);
    expect(apiErr.fieldErrors()).toEqual({ year: "Field required" });
  });

  it("handles error responses that are not envelopes or not JSON", async () => {
    fetchMock.mockResolvedValueOnce(new Response("<html>bad gateway</html>", { status: 502 }));
    const err = await request("GET", "/x").catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).code).toBe("bad_response");
    fetchMock.mockResolvedValueOnce(jsonResponse(500, { oops: true }));
    const err2 = await request("GET", "/x").catch((e: unknown) => e);
    expect((err2 as ApiError).code).toBe("http_error");
  });

  it("reports a rejected fetch as NetworkError", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));
    const err = await request("GET", "/x").catch((e: unknown) => e);
    expect(err).toBeInstanceOf(NetworkError);
  });

  it("passes caller cancellation through as an abort, not a network error", async () => {
    fetchMock.mockImplementation((_url, init) =>
      new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
      }),
    );
    const controller = new AbortController();
    const pending = request("GET", "/x", undefined, controller.signal);
    controller.abort();
    const err = await pending.catch((e: unknown) => e);
    expect(isAbortError(err)).toBe(true);
  });

  it("times out as NetworkError", async () => {
    vi.useFakeTimers();
    fetchMock.mockImplementation((_url, init) =>
      new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
      }),
    );
    const pending = request("GET", "/slow").catch((e: unknown) => e);
    await vi.advanceTimersByTimeAsync(REQUEST_TIMEOUT_MS + 1);
    const err = await pending;
    expect(err).toBeInstanceOf(NetworkError);
    expect((err as NetworkError).message).toMatch(/too long/);
  });

  it("calls the unauthorized handler on not_authenticated", async () => {
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    fetchMock.mockResolvedValue(jsonResponse(401, { error: { code: "not_authenticated", message: "Please log in." } }));
    await request("GET", "/feed").catch(() => undefined);
    expect(handler).toHaveBeenCalledOnce();
  });
});

describe("endpoint functions build the right requests", () => {
  it.each([
    ["getFeed with cursor", () => api.getFeed(5, { created_at: 10, post_id: 3 }), "GET", "/api/feed?limit=5&before_ts=10&before_id=3"],
    ["search encodes the query", () => api.search("a b&c", 4), "GET", "/api/search?q=a%20b%26c&limit=4"],
    ["sendRequest", () => api.sendRequest(7), "POST", "/api/requests"],
    ["acceptRequest", () => api.acceptRequest(7), "POST", "/api/requests/7/accept"],
    ["rejectRequest", () => api.rejectRequest(7), "POST", "/api/requests/7/reject"],
    ["cancelRequest", () => api.cancelRequest(7), "DELETE", "/api/requests/7"],
    ["removeConnection", () => api.removeConnection(7), "DELETE", "/api/connections/7"],
    ["getPath", () => api.getPath(7), "GET", "/api/network/path/7"],
    ["getSuggestions", () => api.getSuggestions(3), "GET", "/api/network/suggestions?limit=3"],
    ["listMutual", () => api.listMutual(7), "GET", "/api/connections/mutual/7"],
    ["updateProfile", () => api.updateProfile({ name: "A", programme: "P", year: 1, bio: "" }), "PUT", "/api/users/me"],
    ["deletePost", () => api.deletePost(9), "DELETE", "/api/posts/9"],
  ])("%s", async (_name, call, method, url) => {
    fetchMock.mockImplementation(() => Promise.resolve(jsonResponse(200, {})));
    await call();
    const [calledUrl, init] = fetchMock.mock.calls[0] ?? [];
    expect([init?.method, calledUrl]).toEqual([method, url]);
  });
});
