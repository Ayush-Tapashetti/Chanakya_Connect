"""P0-1 Accounts: sign up, log in, log out, who am I."""
from __future__ import annotations

from fastapi import APIRouter, Request, Response

from web.deps import Me, Svc
from web.schemas import ErrorEnvelope, LoginRequest, SignUpRequest, UserOut
from web.serializers import to_user_out

router = APIRouter(prefix="/auth", tags=["auth"], responses={"default": {"model": ErrorEnvelope}})


def _start_session(request: Request, user_id: int) -> None:
    request.session.clear()  # fresh session on every login (prevents session fixation)
    request.session["user_id"] = user_id


@router.post("/signup", status_code=201, response_model=UserOut)
def signup(body: SignUpRequest, request: Request, svc: Svc) -> UserOut:
    user = svc.sign_up(**body.model_dump())
    _start_session(request, user.user_id)
    return to_user_out(user)


@router.post("/login", response_model=UserOut)
def login(body: LoginRequest, request: Request, svc: Svc) -> UserOut:
    user = svc.login(body.username, body.password)
    _start_session(request, user.user_id)
    return to_user_out(user)


@router.post("/logout", status_code=204)
def logout(request: Request) -> Response:
    request.session.clear()
    return Response(status_code=204)


@router.get("/me", response_model=UserOut)
def me(user_id: Me, svc: Svc) -> UserOut:
    return to_user_out(svc.get_user(user_id))
