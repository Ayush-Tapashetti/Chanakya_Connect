"""One central place that turns every failure into the same JSON envelope:

    {"error": {"code": "...", "message": "...", "details": [{"field": "...", "message": "..."}]}}

Domain errors map to a status + stable machine-readable code here, so routers
never contain error handling of their own.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from core import errors as e
from web.schemas import ErrorBody, ErrorDetail, ErrorEnvelope

log = logging.getLogger("chanakya.web")


class ApiProblem(Exception):
    """HTTP-level problem raised by routers/dependencies (not a domain rule)."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


# domain error class -> (HTTP status, stable error code)
DOMAIN_ERRORS: dict[type[e.DomainError], tuple[int, str]] = {
    e.InvalidUsername: (422, "invalid_username"),
    e.WeakPassword: (422, "weak_password"),
    e.InvalidProfile: (422, "invalid_profile"),
    e.InvalidPost: (422, "invalid_post"),
    e.DuplicateUsername: (409, "duplicate_username"),
    e.UnknownUser: (404, "unknown_user"),
    e.UnknownPost: (404, "unknown_post"),
    e.AuthFailed: (401, "auth_failed"),
    e.SelfConnection: (400, "self_connection"),
    e.AlreadyConnected: (409, "already_connected"),
    e.DuplicateRequest: (409, "duplicate_request"),
    e.NoPendingRequest: (404, "no_pending_request"),
    e.NotConnected: (404, "not_connected"),
    e.NotPostAuthor: (403, "not_post_author"),
}


def envelope(status: int, code: str, message: str,
             details: list[ErrorDetail] | None = None) -> JSONResponse:
    body = ErrorEnvelope(error=ErrorBody(code=code, message=message, details=details or []))
    return JSONResponse(status_code=status, content=body.model_dump())


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(e.DomainError)
    async def _domain(_: Request, exc: e.DomainError) -> JSONResponse:
        for cls in type(exc).__mro__:  # most specific mapped class wins
            if cls in DOMAIN_ERRORS:
                status, code = DOMAIN_ERRORS[cls]
                return envelope(status, code, str(exc))
        return envelope(400, "domain_error", str(exc))

    @app.exception_handler(ApiProblem)
    async def _problem(_: Request, exc: ApiProblem) -> JSONResponse:
        return envelope(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            ErrorDetail(
                field=".".join(str(p) for p in err["loc"] if p not in ("body", "query", "path")),
                message=str(err["msg"]),
            )
            for err in exc.errors()
        ]
        return envelope(422, "validation_error", "The request is not valid.", details)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        codes = {404: "not_found", 405: "method_not_allowed"}
        return envelope(exc.status_code, codes.get(exc.status_code, "http_error"), str(exc.detail))

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error")  # details go to the log, never to the client
        return envelope(500, "internal_error", "Something went wrong on the server.")
