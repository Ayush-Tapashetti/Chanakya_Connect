import { describe, expect, it } from "vitest";

import { initials, parseSkills, timeAgo } from "./format";

describe("format", () => {
  const now = 1_000_000_000_000;
  it("timeAgo", () => {
    expect(timeAgo(now - 10_000, now)).toBe("just now");
    expect(timeAgo(now - 5 * 60_000, now)).toBe("5 min ago");
    expect(timeAgo(now - 3 * 3_600_000, now)).toBe("3 h ago");
    expect(timeAgo(now - 2 * 86_400_000, now)).toBe("2 d ago");
    expect(timeAgo(now + 5_000, now)).toBe("just now"); // clock skew never shows the future
  });
  it("initials", () => {
    expect(initials("Asha Rao")).toBe("AR");
    expect(initials("  ravi ")).toBe("R");
    expect(initials("")).toBe("?");
  });
  it("parseSkills", () => {
    expect(parseSkills("Python, Go ,, ")).toEqual(["Python", "Go"]);
    expect(parseSkills("")).toEqual([]);
  });
});
