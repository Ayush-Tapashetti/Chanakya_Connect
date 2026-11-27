/**
 * Friendly names for the API shapes. Every shape comes from api.generated.ts, which is
 * produced from the backend contract (docs/openapi.json) by `npm run gen:types`.
 * Never hand-write a response type here: regenerate instead.
 */
import type { components } from "./api.generated";

type S = components["schemas"];

export type Relation = S["Relation"];
export type SendOutcome = S["SendOutcome"];
export type UserSummary = S["UserSummary"];
export type User = S["UserOut"];
export type ProfileView = S["ProfileView"];
export type SearchHit = S["SearchHit"];
export type IncomingRequest = S["IncomingRequest"];
export type SendRequestResult = S["SendRequestResult"];
export type RelationOut = S["RelationOut"];
export type ConnectionPath = S["ConnectionPath"];
export type Suggestion = S["SuggestionOut"];
export type Post = S["PostOut"];
export type Cursor = S["Cursor"];
export type FeedPage = S["FeedPage"];
export type SignUpBody = S["SignUpRequest"];
export type LoginBody = S["LoginRequest"];
export type ProfileUpdateBody = S["ProfileUpdateRequest"];

/** One field-level problem inside the error envelope. */
export interface ErrorDetail {
  field: string;
  message: string;
}

/** The error envelope every failing endpoint returns (see web/errors.py). */
export interface ErrorEnvelope {
  error: { code: string; message: string; details?: ErrorDetail[] };
}
