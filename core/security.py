"""Password hashing. Pure: salt and iteration count are passed in.

PBKDF2-HMAC-SHA256 is a deliberately slow, salted hash. 'Salted' means every
user has their own random bytes mixed in, so two users with the same password
get different hashes and precomputed tables are useless.
"""
from __future__ import annotations

import hashlib
import hmac


def hash_password(password: str, salt: bytes, iterations: int) -> bytes:
    """Return the 32-byte derived key. Same inputs always give the same output."""
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations, dklen=32)


def verify_password(password: str, salt: bytes, iterations: int, expected: bytes) -> bool:
    """Recompute and compare in constant time (no early exit that leaks timing)."""
    return hmac.compare_digest(hash_password(password, salt, iterations), expected)
