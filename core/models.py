"""Plain data types shared by the core engine.

All classes are immutable (frozen) so a value can never change behind the
back of a data structure that holds it. Time is always integer epoch
milliseconds (UTC) passed in by the caller; the core never reads a clock.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum


@dataclass(frozen=True)
class Profile:
    """The editable, validated part of a user."""

    name: str
    programme: str
    year: int
    bio: str
    skills: tuple[str, ...]


@dataclass(frozen=True)
class User:
    """A node of the network. Password data is NOT here (see service layer)."""

    user_id: int
    username: str  # always lowercase
    name: str
    programme: str
    year: int
    bio: str
    skills: tuple[str, ...]
    created_at: int

    def with_profile(self, p: Profile) -> User:
        return replace(
            self, name=p.name, programme=p.programme, year=p.year, bio=p.bio, skills=p.skills
        )


@dataclass(frozen=True)
class Request:
    """A pending, directed edge sender -> receiver."""

    sender_id: int
    receiver_id: int
    created_at: int


@dataclass(frozen=True)
class Post:
    post_id: int
    author_id: int
    body: str
    created_at: int


@dataclass(frozen=True)
class Suggestion:
    """One 'people you may know' entry, with enough detail to explain it."""

    user_id: int
    jaccard: float
    mutual_count: int
    mutual_ids: tuple[int, ...]
    reason: str
    union_size: int = 0  # |N(u) | N(v)|, the Jaccard denominator (0 for fallback entries)


class Relation(Enum):
    """State of an ordered pair (A, B) as seen by A. See docs 03."""

    SELF = "self"
    NONE = "none"
    PENDING_OUT = "pending_out"  # A has sent B a request
    PENDING_IN = "pending_in"  # B has sent A a request
    CONNECTED = "connected"


class Event(Enum):
    SEND = "send"
    CANCEL = "cancel"
    ACCEPT = "accept"
    REJECT = "reject"
    REMOVE = "remove"


class SendOutcome(Enum):
    SENT = "sent"
    AUTO_ACCEPTED = "auto_accepted"  # crossing requests became a connection
