import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { PostComposer } from "../components/PostComposer";
import { envelope, mockServer, renderApp, summary, user } from "../test-utils";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("P0-3 network intelligence in the UI", () => {
  it("draws the shortest chain and its degree on a profile", async () => {
    mockServer({
      "GET /api/auth/me": { body: user },
      "GET /api/users/4": { body: { user: { ...user, user_id: 4, name: "Kiran Shetty", username: "kiran" }, relation: "none", connection_count: 2 } },
      "GET /api/network/path/4": { body: { degree: 3, label: "3rd", chain: [summary(1, "Asha Rao"), summary(2, "Ravi Kumar"), summary(3, "Meera Iyer"), summary(4, "Kiran Shetty")] } },
      "GET /api/connections/mutual/4": { body: [summary(3, "Meera Iyer")] },
    });
    renderApp("/u/4");
    expect(await screen.findByText("3rd degree connection")).toBeInTheDocument();
    expect(screen.getByRole("list", { name: /Chain of introductions: You, then Ravi Kumar, then Meera Iyer, then Kiran Shetty/ })).toBeInTheDocument();
    expect(await screen.findByText("Mutual connections")).toBeInTheDocument();
  });

  it("explains each suggestion with its mutual connections and the Jaccard numbers", async () => {
    mockServer({
      "GET /api/auth/me": { body: user },
      "GET /api/network/suggestions": { body: [
        { user: summary(5, "Sneha Patil"), jaccard: 0.5, mutual_count: 2, union_size: 4, mutual: [summary(2, "Ravi Kumar"), summary(3, "Meera Iyer")], reason: "2 mutual connections" },
        { user: summary(9, "Imran Khan"), jaccard: 0, mutual_count: 0, union_size: 0, mutual: [], reason: "popular on campus" },
      ] },
    });
    renderApp("/discover");
    expect(await screen.findByText("Sneha Patil")).toBeInTheDocument();
    expect(screen.getByText(/2 shared of 4 in either circle = 0.50/)).toBeInTheDocument();
    expect(screen.getByText("Ravi, Meera")).toBeInTheDocument();
    expect(screen.getByText(/Well connected on campus/)).toBeInTheDocument(); // fallback entry, no fake score
  });
});

describe("P0-4 post composer", () => {
  it("refuses an empty post without calling the server", async () => {
    const server = mockServer({});
    render(<PostComposer />);
    await userEvent.click(screen.getByRole("button", { name: "Post" }));
    expect(await screen.findByText("Write something to share first.")).toBeInTheDocument();
    expect(server.calls).toHaveLength(0);
  });

  it("posts, clears the box, and shows the server's message on failure", async () => {
    let fail = true;
    const server = mockServer({
      "POST /api/posts": () => fail
        ? { status: 422, body: envelope("invalid_post", "A post must be 1-1000 characters.") }
        : { status: 201, body: { post_id: 1, author: summary(1, "Asha Rao"), body: "hello", created_at: 1 } },
    });
    render(<PostComposer />);
    const box = screen.getByLabelText("Share a project or idea");
    await userEvent.type(box, "hello");
    await userEvent.click(screen.getByRole("button", { name: "Post" }));
    expect(await screen.findByText("A post must be 1-1000 characters.")).toBeInTheDocument();
    expect(box).toHaveValue("hello"); // kept so nothing is lost
    fail = false;
    await userEvent.click(screen.getByRole("button", { name: "Post" }));
    await vi.waitFor(() => expect(box).toHaveValue(""));
    expect(server.calls.filter((c) => c.key === "POST /api/posts")).toHaveLength(2);
  });
});
