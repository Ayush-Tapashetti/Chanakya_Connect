"""P0-4 Posts and home feed."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Response

from web.deps import Me, Svc
from web.errors import ApiProblem
from web.schemas import Cursor, ErrorEnvelope, FeedPage, PostCreateRequest, PostOut
from web.serializers import to_post_out

router = APIRouter(tags=["posts"], responses={"default": {"model": ErrorEnvelope}})


@router.post("/posts", status_code=201, response_model=PostOut)
def create_post(body: PostCreateRequest, me: Me, svc: Svc) -> PostOut:
    return to_post_out(svc, svc.create_post(me, body.body))


@router.delete("/posts/{post_id}", status_code=204)
def delete_post(post_id: int, me: Me, svc: Svc) -> Response:
    svc.delete_post(me, post_id)
    return Response(status_code=204)


@router.get("/posts/mine", response_model=list[PostOut])
def my_posts(me: Me, svc: Svc) -> list[PostOut]:
    return [to_post_out(svc, p) for p in svc.my_posts(me)]


@router.get("/feed", response_model=FeedPage)
def feed(
    me: Me, svc: Svc,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    before_ts: int | None = None,
    before_id: int | None = None,
) -> FeedPage:
    if (before_ts is None) != (before_id is None):
        raise ApiProblem(422, "invalid_cursor", "Send both before_ts and before_id, or neither.")
    before = None if before_ts is None or before_id is None else (before_ts, before_id)
    posts, has_more = svc.feed_page(me, limit, before)
    last = posts[-1] if posts else None
    return FeedPage(
        posts=[to_post_out(svc, p) for p in posts],
        next_cursor=Cursor(created_at=last.created_at, post_id=last.post_id) if has_more and last else None,
    )
