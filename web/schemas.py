"""Request and response shapes of the HTTP API (JSON, snake_case).

These models ARE the contract: FastAPI turns them into docs/openapi.json and the
React app generates its TypeScript types from that file. Domain objects are never
returned directly, so changes inside core/ do not leak to the browser.

Request limits here are loose payload-size guards only. The real rules (username
format, password length, profile limits, post length) live in core/validation.py,
the single source of truth, and come back as named error codes.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from core.models import Relation, SendOutcome


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")  # unknown fields are rejected


# ----------------------------------------------------------------- requests
class SignUpRequest(_Request):
    username: str = Field(max_length=64)
    password: str = Field(max_length=256)
    name: str = Field(max_length=200)
    programme: str = Field(max_length=200)
    year: int
    bio: str = Field(default="", max_length=2000)
    skills: list[str] = Field(default_factory=list, max_length=100)


class LoginRequest(_Request):
    username: str = Field(max_length=64)
    password: str = Field(max_length=256)


class ProfileUpdateRequest(_Request):
    name: str = Field(max_length=200)
    programme: str = Field(max_length=200)
    year: int
    bio: str = Field(default="", max_length=2000)
    skills: list[str] = Field(default_factory=list, max_length=100)


class SendRequestBody(_Request):
    receiver_id: int = Field(ge=1)


class PostCreateRequest(_Request):
    body: str = Field(max_length=5000)


# ---------------------------------------------------------------- responses
class UserSummary(BaseModel):
    user_id: int
    username: str
    name: str
    programme: str
    year: int


class UserOut(UserSummary):
    bio: str
    skills: list[str]
    created_at: int


class ProfileView(BaseModel):
    user: UserOut
    relation: Relation  # the viewer's relation to this user
    connection_count: int


class SearchHit(BaseModel):
    user: UserSummary
    relation: Relation


class IncomingRequest(BaseModel):
    user: UserSummary  # who sent it
    created_at: int


class SendRequestResult(BaseModel):
    outcome: SendOutcome
    relation: Relation


class RelationOut(BaseModel):
    relation: Relation


class ConnectionPath(BaseModel):
    degree: int | None  # 0 = you, 1 = direct, None = no path
    label: str  # "1st", "2nd", "Not connected", ...
    chain: list[UserSummary] | None  # you -> ... -> them


class SuggestionOut(BaseModel):
    user: UserSummary
    jaccard: float
    mutual_count: int
    union_size: int  # Jaccard = mutual_count / union_size
    mutual: list[UserSummary]
    reason: str


class PostOut(BaseModel):
    post_id: int
    author: UserSummary
    body: str
    created_at: int


class Cursor(BaseModel):
    created_at: int
    post_id: int


class FeedPage(BaseModel):
    posts: list[PostOut]
    next_cursor: Cursor | None  # pass back as before_ts / before_id for older posts


class HealthOut(BaseModel):
    status: Literal["ok"]


# ------------------------------------------------------------ error envelope
class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)


class ErrorEnvelope(BaseModel):
    error: ErrorBody
