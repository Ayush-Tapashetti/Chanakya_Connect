import { describe, expect, it } from "vitest";

import { ApiError } from "./api";
import { mapServerError, validateAccount, validateProfileValues } from "./forms";

const ok = { name: "Asha", programme: "B.Tech CSE", year: "2", bio: "", skills: "" };

describe("client validation", () => {
  it("accepts good input and rejects bad account fields", () => {
    expect(validateAccount("Asha_01", "longenough")).toEqual({});
    expect(Object.keys(validateAccount("a", "short")).sort()).toEqual(["password", "username"]);
  });
  it("checks profile limits", () => {
    expect(validateProfileValues(ok, [])).toEqual({});
    expect(Object.keys(validateProfileValues({ ...ok, name: " ", year: "9", bio: "x".repeat(281) }, [])).sort())
      .toEqual(["bio", "name", "year"]);
    expect(validateProfileValues(ok, Array(16).fill("a"))["skills"]).toBeDefined();
  });
});

describe("mapServerError", () => {
  it("maps codes to fields", () => {
    expect(mapServerError(new ApiError(409, "duplicate_username", "That username is taken.")).fields)
      .toEqual({ username: "That username is taken." });
    expect(mapServerError(new ApiError(422, "weak_password", "Password must be 8-128 characters.")).fields["password"]).toBeDefined();
    expect(mapServerError(new ApiError(422, "invalid_post", "A post must be 1-1000 characters.")).fields["body"]).toBeDefined();
  });
  it("maps validation details and profile messages", () => {
    const v = new ApiError(422, "validation_error", "bad", [{ field: "year", message: "Field required" }]);
    expect(mapServerError(v).fields).toEqual({ year: "Field required" });
    expect(mapServerError(new ApiError(422, "invalid_profile", "Bio must be at most 280 characters.")).fields["bio"]).toBeDefined();
    expect(mapServerError(new ApiError(422, "invalid_profile", "At most 15 skills allowed.")).fields["skills"]).toBeDefined();
  });
  it("falls back to a general message", () => {
    expect(mapServerError(new ApiError(401, "auth_failed", "Wrong username or password.")))
      .toEqual({ fields: {}, general: "Wrong username or password." });
    expect(mapServerError(new Error("boom")).general).toBe("boom");
  });
});
