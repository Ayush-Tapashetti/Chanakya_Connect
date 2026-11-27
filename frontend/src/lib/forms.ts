/**
 * Form helpers. Client-side checks mirror the backend limits (core/validation.py) only for
 * fast feedback; the server stays the authority and its errors are mapped back to fields.
 */
import { ApiError } from "./api";

export interface ProfileValues {
  name: string;
  programme: string;
  year: string; // from a <select>, so text
  bio: string;
  skills: string; // comma separated
}

export type FieldErrors = Record<string, string>;

export const USERNAME_RE = /^[a-z0-9_]{3,20}$/;

export function validateAccount(username: string, password: string): FieldErrors {
  const errors: FieldErrors = {};
  if (!USERNAME_RE.test(username.trim().toLowerCase())) {
    errors["username"] = "Use 3-20 characters: letters, digits or underscore.";
  }
  if (password.length < 8 || password.length > 128) errors["password"] = "Use 8-128 characters.";
  return errors;
}

export function validateProfileValues(v: ProfileValues, skills: string[]): FieldErrors {
  const errors: FieldErrors = {};
  if (v.name.trim().length < 1 || v.name.trim().length > 60) errors["name"] = "Enter a name up to 60 characters.";
  if (v.programme.trim().length < 1 || v.programme.trim().length > 60) errors["programme"] = "Enter your programme, up to 60 characters.";
  if (!["1", "2", "3", "4"].includes(v.year)) errors["year"] = "Choose your year.";
  if (v.bio.trim().length > 280) errors["bio"] = "Keep the bio to 280 characters.";
  if (skills.length > 15) errors["skills"] = "At most 15 skills.";
  else if (skills.some((s) => s.length > 30)) errors["skills"] = "Each skill can be up to 30 characters.";
  return errors;
}

export interface MappedError {
  fields: FieldErrors;
  general: string | null;
}

/** Put a server error next to the right input; anything else becomes a form-level message. */
export function mapServerError(err: Error): MappedError {
  if (!(err instanceof ApiError)) return { fields: {}, general: err.message };
  switch (err.code) {
    case "validation_error": {
      const fields = err.fieldErrors();
      return Object.keys(fields).length ? { fields, general: null } : { fields: {}, general: err.message };
    }
    case "invalid_username":
    case "duplicate_username":
      return { fields: { username: err.message }, general: null };
    case "weak_password":
      return { fields: { password: err.message }, general: null };
    case "invalid_post":
      return { fields: { body: err.message }, general: null };
    case "invalid_profile": {
      const m = /^(Name|Programme|Year|Bio)\b/.exec(err.message);
      if (m?.[1]) return { fields: { [m[1].toLowerCase()]: err.message }, general: null };
      if (/skill/i.test(err.message)) return { fields: { skills: err.message }, general: null };
      return { fields: {}, general: err.message };
    }
    default:
      return { fields: {}, general: err.message };
  }
}
