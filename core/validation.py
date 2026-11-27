"""Pure input validation. Each function returns the cleaned value or raises."""
from __future__ import annotations

import re
from collections.abc import Iterable

from core.errors import InvalidPost, InvalidProfile, InvalidUsername, WeakPassword
from core.models import Profile

_USERNAME_RE = re.compile(r"[a-z0-9_]{3,20}")

MAX_NAME = 60
MAX_PROGRAMME = 60
MAX_BIO = 280
MAX_SKILLS = 15
MAX_SKILL_LEN = 30
MAX_POST = 1000


def normalize_username(raw: str) -> str:
    """Trim and lowercase, then require 3-20 chars of a-z, 0-9, underscore."""
    if not isinstance(raw, str):
        raise InvalidUsername("Username must be text.")
    name = raw.strip().lower()
    if not _USERNAME_RE.fullmatch(name):
        raise InvalidUsername("Username must be 3-20 characters: letters, digits or underscore.")
    return name


def validate_password(raw: str) -> None:
    if not isinstance(raw, str) or not (8 <= len(raw) <= 128):
        raise WeakPassword("Password must be 8-128 characters.")


def validate_profile(
    name: str, programme: str, year: int, bio: str, skills: Iterable[str]
) -> Profile:
    """Trim text, enforce length limits, de-duplicate skills (case-insensitive)."""
    name = name.strip()
    programme = programme.strip()
    bio = bio.strip()
    if not (1 <= len(name) <= MAX_NAME):
        raise InvalidProfile(f"Name must be 1-{MAX_NAME} characters.")
    if not (1 <= len(programme) <= MAX_PROGRAMME):
        raise InvalidProfile(f"Programme must be 1-{MAX_PROGRAMME} characters.")
    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(year, bool) or not isinstance(year, int) or not (1 <= year <= 4):
        raise InvalidProfile("Year must be a number from 1 to 4.")
    if len(bio) > MAX_BIO:
        raise InvalidProfile(f"Bio must be at most {MAX_BIO} characters.")

    cleaned: list[str] = []
    seen: set[str] = set()
    for skill in skills:
        skill = skill.strip()
        if not skill:
            continue
        if len(skill) > MAX_SKILL_LEN:
            raise InvalidProfile(f"Each skill must be at most {MAX_SKILL_LEN} characters.")
        key = skill.lower()
        if key in seen:  # keep the first spelling, drop repeats
            continue
        seen.add(key)
        cleaned.append(skill)
    if len(cleaned) > MAX_SKILLS:
        raise InvalidProfile(f"At most {MAX_SKILLS} skills allowed.")
    return Profile(name, programme, year, bio, tuple(cleaned))


def validate_post_body(raw: str) -> str:
    body = raw.strip() if isinstance(raw, str) else ""
    if not (1 <= len(body) <= MAX_POST):
        raise InvalidPost(f"A post must be 1-{MAX_POST} characters.")
    return body
