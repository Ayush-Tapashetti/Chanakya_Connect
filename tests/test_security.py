import pytest

from core.errors import InvalidPost, InvalidProfile, InvalidUsername, WeakPassword
from core.security import hash_password, verify_password
from core.validation import (
    normalize_username, validate_password, validate_post_body, validate_profile,
)

SALT = b"s" * 16


def test_hash_is_deterministic_and_not_plaintext():
    h = hash_password("secret123", SALT, 1000)
    assert h == hash_password("secret123", SALT, 1000)
    assert b"secret123" not in h and len(h) == 32


def test_salt_changes_hash():
    assert hash_password("secret123", SALT, 1000) != hash_password("secret123", b"t" * 16, 1000)


def test_verify():
    h = hash_password("secret123", SALT, 1000)
    assert verify_password("secret123", SALT, 1000, h)
    assert not verify_password("secret124", SALT, 1000, h)


def test_username_rules():
    assert normalize_username("  Asha_01 ") == "asha_01"
    for bad in ["ab", "a" * 21, "has space", "dot.name", "", "नाम123"]:
        with pytest.raises(InvalidUsername):
            normalize_username(bad)


def test_password_rules():
    validate_password("12345678")
    for bad in ["short", "x" * 129]:
        with pytest.raises(WeakPassword):
            validate_password(bad)


def test_profile_cleaning_and_limits():
    p = validate_profile(" Asha ", "CSE", 2, " hi ", ["Python", "python", " ", "C++"])
    assert (p.name, p.bio, p.skills) == ("Asha", "hi", ("Python", "C++"))
    for kwargs in [
        dict(name="", programme="CSE", year=2, bio="", skills=[]),
        dict(name="A", programme="", year=2, bio="", skills=[]),
        dict(name="A", programme="CSE", year=5, bio="", skills=[]),
        dict(name="A", programme="CSE", year=True, bio="", skills=[]),
        dict(name="A", programme="CSE", year=2, bio="x" * 281, skills=[]),
        dict(name="A", programme="CSE", year=2, bio="", skills=["s" * 31]),
        dict(name="A", programme="CSE", year=2, bio="", skills=[f"s{i}" for i in range(16)]),
    ]:
        with pytest.raises(InvalidProfile):
            validate_profile(**kwargs)  # type: ignore[arg-type]


def test_post_body():
    assert validate_post_body("  hello ") == "hello"
    for bad in ["", "   ", "x" * 1001]:
        with pytest.raises(InvalidPost):
            validate_post_body(bad)
