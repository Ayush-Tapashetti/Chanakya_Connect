import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { RelationActions } from "../components/RelationActions";
import { envelope, mockServer, renderApp, summary, user } from "../test-utils";
import { render } from "@testing-library/react";

afterEach(() => {
  vi.unstubAllGlobals();
});

const notLoggedIn = { status: 401, body: envelope("not_authenticated", "Please log in.") };

describe("login", () => {
  it("logs in and lands on the (empty) feed", async () => {
    const server = mockServer({
      "GET /api/auth/me": notLoggedIn,
      "POST /api/auth/login": { body: user },
    });
    renderApp("/login");
    const u = userEvent.setup();
    await u.type(await screen.findByLabelText("Username"), "asha");
    await u.type(screen.getByLabelText("Password"), "demo12345");
    await u.click(screen.getByRole("button", { name: "Log in" }));
    expect(await screen.findByText("Nothing here yet")).toBeInTheDocument();
    expect(server.calls.find((c) => c.key === "POST /api/auth/login")?.body).toEqual({ username: "asha", password: "demo12345" });
    expect(screen.getByTestId("where")).toHaveTextContent("/");
  });

  it("shows the server message and keeps what was typed when login fails", async () => {
    mockServer({
      "GET /api/auth/me": notLoggedIn,
      "POST /api/auth/login": { status: 401, body: envelope("auth_failed", "Wrong username or password.") },
    });
    renderApp("/login");
    const u = userEvent.setup();
    await u.type(await screen.findByLabelText("Username"), "asha");
    await u.type(screen.getByLabelText("Password"), "wrong-pass");
    await u.click(screen.getByRole("button", { name: "Log in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Wrong username or password.");
    expect(screen.getByLabelText("Username")).toHaveValue("asha");
    expect(screen.getByTestId("where")).toHaveTextContent("/login");
  });

  it("redirects anonymous visitors from a protected page to login", async () => {
    mockServer({ "GET /api/auth/me": notLoggedIn });
    renderApp("/network");
    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
    expect(screen.getByTestId("where")).toHaveTextContent("/login");
  });
});

describe("signup", () => {
  it("checks fields before sending anything, then maps a server error to the username field", async () => {
    const server = mockServer({
      "GET /api/auth/me": notLoggedIn,
      "POST /api/auth/signup": { status: 409, body: envelope("duplicate_username", "That username is taken.") },
    });
    renderApp("/signup");
    const u = userEvent.setup();
    await u.click(await screen.findByRole("button", { name: "Create account" }));
    expect(await screen.findAllByText(/3-20 characters|Enter a name|Choose your year/)).not.toHaveLength(0);
    expect(server.calls.some((c) => c.key === "POST /api/auth/signup")).toBe(false);

    await u.type(screen.getByLabelText("Username"), "asha");
    await u.type(screen.getByLabelText("Password"), "longenough");
    await u.type(screen.getByLabelText("Full name"), "Asha Rao");
    await u.type(screen.getByLabelText("Programme"), "B.Tech CSE");
    await u.selectOptions(screen.getByLabelText("Year"), "3");
    await u.type(screen.getByLabelText("Skills"), "Python, Go");
    await u.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText("That username is taken.")).toBeInTheDocument();
    expect(server.calls.find((c) => c.key === "POST /api/auth/signup")?.body).toMatchObject({
      username: "asha", year: 3, skills: ["Python", "Go"],
    });
  });
});

describe("connection buttons", () => {
  it("Connect becomes Request sent immediately, with Cancel available", async () => {
    mockServer({ "POST /api/requests": { status: 201, body: { outcome: "sent", relation: "pending_out" } } });
    render(<RelationActions userId={2} relation="none" />);
    await userEvent.click(screen.getByRole("button", { name: "Connect" }));
    expect(await screen.findByText("Request sent")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Cancel request" })).toBeInTheDocument();
  });

  it("shows the server's reason when a request is refused", async () => {
    mockServer({ "POST /api/requests": { status: 409, body: envelope("duplicate_request", "A request is already pending.") } });
    render(<RelationActions userId={2} relation="none" />);
    await userEvent.click(screen.getByRole("button", { name: "Connect" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("A request is already pending.");
    expect(screen.getByRole("button", { name: "Connect" })).toBeEnabled(); // can try again
  });

  it("Remove asks for confirmation first", async () => {
    const server = mockServer({ "DELETE /api/connections/2": { status: 204 } });
    render(<RelationActions userId={2} relation="connected" />);
    await userEvent.click(screen.getByRole("button", { name: "Remove" }));
    expect(server.calls.some((c) => c.key.startsWith("DELETE"))).toBe(false);
    await userEvent.click(within(screen.getByRole("group")).getByRole("button", { name: "Yes" }));
    expect(await screen.findByRole("button", { name: "Connect" })).toBeInTheDocument();
  });
});

describe("search as you type", () => {
  it("suggests matches and opens the profile with the keyboard", async () => {
    mockServer({
      "GET /api/auth/me": { body: user },
      "GET /api/search": (url) => ({ body: url.searchParams.get("q") === "ra"
        ? [{ user: summary(2, "Ravi Kumar"), relation: "none" }] : [] }),
      "GET /api/users/2": { body: { user: { ...user, user_id: 2, name: "Ravi Kumar", username: "ravi" }, relation: "none", connection_count: 0 } },
      "GET /api/network/path/2": { body: { degree: null, label: "Not connected", chain: null } },
      "GET /api/connections/mutual/2": { body: [] },
    });
    renderApp("/");
    const u = userEvent.setup();
    await u.type(await screen.findByRole("combobox", { name: "Search students" }), "ra");
    expect(await screen.findByRole("option", { name: /Ravi Kumar/ })).toBeInTheDocument();
    await u.keyboard("{ArrowDown}{Enter}");
    await waitFor(() => expect(screen.getByTestId("where")).toHaveTextContent("/u/2"));
    expect(await screen.findByRole("heading", { name: "Ravi Kumar" })).toBeInTheDocument();
    expect(await screen.findByText(/No chain of introductions/)).toBeInTheDocument();
  });
});

describe("degraded states", () => {
  it("tells the user when the server cannot be reached", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))));
    renderApp("/login");
    expect(await screen.findByText(/Cannot reach the server/)).toBeInTheDocument();
  });

  it("shows a retryable error when a page's data fails", async () => {
    mockServer({
      "GET /api/auth/me": { body: user },
      "GET /api/connections": { status: 500, body: envelope("internal_error", "Something went wrong on the server.") },
    });
    renderApp("/network");
    expect(await screen.findByText("Something went wrong on the server.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});
