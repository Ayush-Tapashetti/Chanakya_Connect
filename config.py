"""Settings read from environment variables (see .env.example).

Lives OUTSIDE core/ because reading the environment is I/O. Nothing secret has
a built-in default: SECRET_KEY is None unless the environment provides it, and
the web app asks for `require_secret=True` so it refuses to start without one.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass


class ConfigError(ValueError):
    pass


def _to_int(env: Mapping[str, str], name: str, default: int, minimum: int) -> int:
    raw = env.get(name, str(default))
    try:
        value = int(raw)
    except ValueError:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from None
    if value < minimum:
        raise ConfigError(f"{name} must be >= {minimum}, got {value}")
    return value


def _to_bool(env: Mapping[str, str], name: str) -> bool:
    return env.get(name, "0").strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    secret_key: str | None
    database_path: str
    pbkdf2_iterations: int
    host: str
    port: int
    debug: bool
    seed_demo: bool
    frontend_origin: str
    frontend_dist: str

    @staticmethod
    def from_env(env: Mapping[str, str], require_secret: bool = False) -> Config:
        secret = env.get("SECRET_KEY") or None
        if require_secret and (secret is None or secret == "change-me"):
            raise ConfigError("SECRET_KEY must be set to a long random value")
        return Config(
            secret_key=secret,
            database_path=env.get("DATABASE_PATH", "data/app.db"),
            pbkdf2_iterations=_to_int(env, "PBKDF2_ITERATIONS", 600_000, minimum=1_000),
            host=env.get("HOST", "127.0.0.1"),
            port=_to_int(env, "PORT", 8000, minimum=1),
            debug=_to_bool(env, "APP_DEBUG"),
            seed_demo=_to_bool(env, "SEED_DEMO"),
            frontend_origin=env.get("FRONTEND_ORIGIN", "http://localhost:5173"),
            frontend_dist=env.get("FRONTEND_DIST", "frontend/dist"),
        )


def load_config(require_secret: bool = False) -> Config:
    """Load .env if python-dotenv is installed, then read the real environment."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:  # optional convenience only
        pass
    return Config.from_env(os.environ, require_secret=require_secret)
