import { render } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router-dom";
import { vi } from "vitest";

import App from "./App";
import { AuthProvider } from "./hooks/useAuth";

type Reply = { status?: number; body?: unknown };
type Handler = Reply | ((url: URL, init: RequestInit | undefined) => Reply);

export const user = {
  user_id: 1, username: "asha", name: "Asha Rao", programme: "B.Tech CSE", year: 3,
  bio: "Building a bus tracker.", skills: ["Python"], created_at: 1,
};
export const summary = (id: number, name: string) => ({
  user_id: id, username: name.split(" ")[0]?.toLowerCase() ?? "x", name, programme: "B.Tech CSE", year: 2,
});
export const envelope = (code: string, message: string) => ({ error: { code, message, details: [] } });

/** Replace fetch with a router keyed "METHOD /api/path" (query string ignored when matching). */
export function mockServer(handlers: Record<string, Handler>) {
  const calls: Array<{ key: string; body: unknown }> = [];
  const defaults: Record<string, Handler> = {
    "GET /api/health": { body: { status: "ok" } },
    "GET /api/requests/incoming": { body: [] },
    "GET /api/requests/outgoing": { body: [] },
    "GET /api/network/suggestions": { body: [] },
    "GET /api/feed": { body: { posts: [], next_cursor: null } },
    "GET /api/posts/mine": { body: [] },
  };
  const all = { ...defaults, ...handlers };
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), "http://localhost");
    const method = init?.method ?? "GET";
    const key = `${method} ${url.pathname}`;
    calls.push({ key, body: init?.body ? (JSON.parse(String(init.body)) as unknown) : undefined });
    const handler = all[key];
    const reply = typeof handler === "function" ? handler(url, init) : (handler ?? { status: 404, body: envelope("not_found", `no mock for ${key}`) });
    const status = reply.status ?? 200;
    return Promise.resolve(new Response(status === 204 || reply.body === undefined ? null : JSON.stringify(reply.body), { status }));
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls, fetchMock };
}

function Where() {
  return <output data-testid="where">{useLocation().pathname}</output>;
}

export function renderApp(route = "/") {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider><App /><Where /></AuthProvider>
    </MemoryRouter>,
  );
}
