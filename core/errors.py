"""Domain errors for the core engine.

Every rule the engine enforces raises one of these named types. They carry a
human-readable message and know nothing about HTTP or the database; the
interface layer decides how to show them (flash message, console print, ...).
"""
from __future__ import annotations


class DomainError(Exception):
    """Base class: catch this to handle any rule violation."""


# --- input validation -------------------------------------------------------
class InvalidUsername(DomainError):
    pass


class WeakPassword(DomainError):
    pass


class InvalidProfile(DomainError):
    pass


class InvalidPost(DomainError):
    pass


# --- accounts ---------------------------------------------------------------
class DuplicateUsername(DomainError):
    pass


class UnknownUser(DomainError):
    pass


class AuthFailed(DomainError):
    """Login failed. Deliberately generic: never says which part was wrong."""


# --- connections ------------------------------------------------------------
class SelfConnection(DomainError):
    pass


class AlreadyConnected(DomainError):
    pass


class DuplicateRequest(DomainError):
    pass


class NoPendingRequest(DomainError):
    pass


class NotConnected(DomainError):
    pass


# --- posts ------------------------------------------------------------------
class UnknownPost(DomainError):
    pass


class NotPostAuthor(DomainError):
    pass
