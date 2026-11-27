/**
 * The ONLY place that calls fetch. One generic `request`, one thin function per endpoint.
 * Pages and hooks import these functions and the types from ../types/api.
 */
import type {
  ConnectionPath, Cursor, ErrorDetail, ErrorEnvelope, FeedPage, IncomingRequest, LoginBody,
  Post, ProfileUpdateBody, ProfileView, RelationOut, SearchHit, SendRequestResult, SignUpBody,
  Suggestion, User, UserSummary,
} from "../types/api";

const BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "/api";
export const REQUEST_TIMEOUT_MS = 10_000;

/** The server answered with an error (4xx/5xx). Carries the parsed envelope. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: ErrorDetail[];

  constructor(status: number, code: string, message: string, details: ErrorDetail[] = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }

  /** field name -> message, for showing server validation errors next to inputs. */
  fieldErrors(): Record<string, string> {
    const out: Record<string, string> = {};
    for (const d of this.details) out[d.field] = d.message;
    return out;
  }
}

/** The server could not be reached (offline, down, or too slow). */
export class NetworkError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "NetworkError";
  }
}

export function isAbortError(e: unknown): boolean {
  return e instanceof DOMException && e.name === "AbortError";
}

let onUnauthorized: (() => void) | null = null;
/** The auth provider registers here so an expired session logs the user out everywhere. */
export function setUnauthorizedHandler(fn: (() => void) | null): void {
  onUnauthorized = fn;
}

function isEnvelope(data: unknown): data is ErrorEnvelope {
  if (typeof data !== "object" || data === null || !("error" in data)) return false;
  const err = (data as { error: unknown }).error;
  return (
    typeof err === "object" && err !== null &&
    typeof (err as { code?: unknown }).code === "string" &&
    typeof (err as { message?: unknown }).message === "string"
  );
}

function toApiError(status: number, data: unknown): ApiError {
  if (isEnvelope(data)) {
    const { code, message, details } = data.error;
    return new ApiError(status, code, message, details ?? []);
  }
  return new ApiError(status, "http_error", `The request failed (${status}).`);
}

export async function request<T>(
  method: "GET" | "POST" | "PUT" | "DELETE",
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  // Combine the caller's cancel signal with our own timeout.
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, REQUEST_TIMEOUT_MS);
  const forwardAbort = (): void => controller.abort();
  if (signal?.aborted) controller.abort();
  else signal?.addEventListener("abort", forwardAbort, { once: true });

  try {
    let res: Response;
    try {
      res = await fetch(`${BASE_URL}${path}`, {
        method,
        credentials: "include",
        headers: body === undefined ? undefined : { "Content-Type": "application/json" },
        body: body === undefined ? undefined : JSON.stringify(body),
        signal: controller.signal,
      });
    } catch (err) {
      if (signal?.aborted) throw err; // the caller cancelled: not an error to report
      throw new NetworkError(
        timedOut ? "The server took too long to respond." : "Cannot reach the server.",
      );
    }

    if (res.status === 204) return undefined as T; // endpoints typed Promise<void>
    const text = await res.text();
    let data: unknown = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        throw new ApiError(res.status, "bad_response", "The server sent an unreadable response.");
      }
    }
    if (!res.ok) {
      const apiError = toApiError(res.status, data);
      if (apiError.code === "not_authenticated") onUnauthorized?.();
      throw apiError;
    }
    return data as T; // trusted: the shape comes from the generated contract
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", forwardAbort);
  }
}

// ---------------------------------------------------------------- endpoints
export const health = (signal?: AbortSignal) =>
  request<{ status: "ok" }>("GET", "/health", undefined, signal);

// accounts (P0-1)
export const signup = (body: SignUpBody) => request<User>("POST", "/auth/signup", body);
export const login = (body: LoginBody) => request<User>("POST", "/auth/login", body);
export const logout = () => request<void>("POST", "/auth/logout");
export const me = (signal?: AbortSignal) => request<User>("GET", "/auth/me", undefined, signal);
export const getProfile = (id: number, signal?: AbortSignal) =>
  request<ProfileView>("GET", `/users/${id}`, undefined, signal);
export const updateProfile = (body: ProfileUpdateBody) => request<User>("PUT", "/users/me", body);

// search (P0-5)
export const search = (q: string, limit = 8, signal?: AbortSignal) =>
  request<SearchHit[]>("GET", `/search?q=${encodeURIComponent(q)}&limit=${limit}`, undefined, signal);

// connections (P0-2)
export const listConnections = (signal?: AbortSignal) =>
  request<UserSummary[]>("GET", "/connections", undefined, signal);
export const listMutual = (id: number, signal?: AbortSignal) =>
  request<UserSummary[]>("GET", `/connections/mutual/${id}`, undefined, signal);
export const removeConnection = (id: number) => request<void>("DELETE", `/connections/${id}`);
export const incomingRequests = (signal?: AbortSignal) =>
  request<IncomingRequest[]>("GET", "/requests/incoming", undefined, signal);
export const outgoingRequests = (signal?: AbortSignal) =>
  request<UserSummary[]>("GET", "/requests/outgoing", undefined, signal);
export const sendRequest = (receiverId: number) =>
  request<SendRequestResult>("POST", "/requests", { receiver_id: receiverId });
export const acceptRequest = (senderId: number) =>
  request<RelationOut>("POST", `/requests/${senderId}/accept`);
export const rejectRequest = (senderId: number) =>
  request<RelationOut>("POST", `/requests/${senderId}/reject`);
export const cancelRequest = (receiverId: number) =>
  request<void>("DELETE", `/requests/${receiverId}`);

// network intelligence (P0-3)
export const getPath = (id: number, signal?: AbortSignal) =>
  request<ConnectionPath>("GET", `/network/path/${id}`, undefined, signal);
export const getSuggestions = (limit = 10, signal?: AbortSignal) =>
  request<Suggestion[]>("GET", `/network/suggestions?limit=${limit}`, undefined, signal);

// posts and feed (P0-4)
export const createPost = (body: string) => request<Post>("POST", "/posts", { body });
export const deletePost = (id: number) => request<void>("DELETE", `/posts/${id}`);
export const myPosts = (signal?: AbortSignal) =>
  request<Post[]>("GET", "/posts/mine", undefined, signal);
export const getFeed = (limit = 20, before?: Cursor, signal?: AbortSignal) => {
  const cursor = before ? `&before_ts=${before.created_at}&before_id=${before.post_id}` : "";
  return request<FeedPage>("GET", `/feed?limit=${limit}${cursor}`, undefined, signal);
};
