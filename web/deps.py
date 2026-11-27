"""FastAPI dependencies: the service and the logged-in user."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from core.errors import UnknownUser
from service.app_service import AppService
from web.errors import ApiProblem


def get_service(request: Request) -> AppService:
    service: AppService = request.app.state.service
    return service


def current_user_id(request: Request, svc: Annotated[AppService, Depends(get_service)]) -> int:
    """The acting user comes ONLY from the signed session cookie, never from the request body."""
    user_id = request.session.get("user_id")
    if not isinstance(user_id, int):
        raise ApiProblem(401, "not_authenticated", "Please log in.")
    try:
        svc.get_user(user_id)
    except UnknownUser:  # e.g. database was reset while the cookie lived on
        request.session.clear()
        raise ApiProblem(401, "not_authenticated", "Please log in.") from None
    return user_id


Svc = Annotated[AppService, Depends(get_service)]
Me = Annotated[int, Depends(current_user_id)]
