"""FastAPI application factory.

`create_app` receives an already-built AppService, so tests can pass one backed by
an in-memory database and routers never construct services themselves.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from service.app_service import AppService
from web.errors import install_error_handlers
from web.routers import auth, connections, posts, users
from web.schemas import HealthOut

SESSION_COOKIE = "cc_session"
SESSION_SECONDS = 7 * 24 * 3600


def create_app(
    service: AppService,
    *,
    secret_key: str,
    frontend_origin: str = "http://localhost:5173",
    frontend_dist: Path | None = None,
    https_only: bool = False,
) -> FastAPI:
    app = FastAPI(title="Chanakya Connect API", version="1.0.0",
                  docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.service = service

    # Cookie only carries the signed user id. HttpOnly (JS cannot read it), SameSite=Lax.
    app.add_middleware(SessionMiddleware, secret_key=secret_key, session_cookie=SESSION_COOKIE,
                       max_age=SESSION_SECONDS, same_site="lax", https_only=https_only)
    app.add_middleware(CORSMiddleware, allow_origins=[frontend_origin], allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Content-Type"])
    install_error_handlers(app)

    api = APIRouter(prefix="/api")
    for module in (auth, users, connections, posts):
        api.include_router(module.router)

    @api.get("/health", response_model=HealthOut, tags=["meta"])
    def health() -> HealthOut:
        return HealthOut(status="ok")

    app.include_router(api)
    if frontend_dist is not None:
        _mount_frontend(app, frontend_dist)
    return app


def _mount_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the built React app so one process runs the whole product."""
    index = dist / "index.html"
    if not index.is_file():
        return
    root = dist.resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise StarletteHTTPException(404, "No such endpoint.")
        candidate = (root / full_path).resolve()
        if candidate.is_file() and candidate.is_relative_to(root):  # blocks ../ traversal
            return FileResponse(candidate)
        return FileResponse(index)  # client-side routes (React Router) fall back to the app
