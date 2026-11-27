"""P0-1 profiles and P0-5 search."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from web.deps import Me, Svc
from web.schemas import ErrorEnvelope, ProfileUpdateRequest, ProfileView, SearchHit, UserOut
from web.serializers import to_summary, to_user_out

router = APIRouter(tags=["users"], responses={"default": {"model": ErrorEnvelope}})


@router.get("/users/{user_id}", response_model=ProfileView)
def get_profile(user_id: int, me: Me, svc: Svc) -> ProfileView:
    return ProfileView(
        user=to_user_out(svc.get_user(user_id)),
        relation=svc.relation(me, user_id),
        connection_count=svc.connection_count(user_id),
    )


@router.put("/users/me", response_model=UserOut)
def update_profile(body: ProfileUpdateRequest, me: Me, svc: Svc) -> UserOut:
    return to_user_out(svc.update_profile(me, **body.model_dump()))


@router.get("/search", response_model=list[SearchHit])
def search(
    me: Me, svc: Svc,
    q: Annotated[str, Query(max_length=100)] = "",
    limit: Annotated[int, Query(ge=1, le=20)] = 8,
) -> list[SearchHit]:
    return [SearchHit(user=to_summary(u), relation=r) for u, r in svc.search_for(me, q, limit)]
