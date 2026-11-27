"""Domain objects -> response schemas (no rules, just shape conversion)."""
from __future__ import annotations

from core.models import Post, Suggestion, User
from service.app_service import AppService
from web.schemas import PostOut, SuggestionOut, UserOut, UserSummary


def to_summary(u: User) -> UserSummary:
    return UserSummary(user_id=u.user_id, username=u.username, name=u.name,
                       programme=u.programme, year=u.year)


def to_user_out(u: User) -> UserOut:
    return UserOut(user_id=u.user_id, username=u.username, name=u.name, programme=u.programme,
                   year=u.year, bio=u.bio, skills=list(u.skills), created_at=u.created_at)


def to_post_out(svc: AppService, p: Post) -> PostOut:
    return PostOut(post_id=p.post_id, author=to_summary(svc.get_user(p.author_id)),
                   body=p.body, created_at=p.created_at)


def to_suggestion_out(svc: AppService, s: Suggestion) -> SuggestionOut:
    return SuggestionOut(
        user=to_summary(svc.get_user(s.user_id)), jaccard=s.jaccard, mutual_count=s.mutual_count,
        union_size=s.union_size, mutual=[to_summary(svc.get_user(i)) for i in s.mutual_ids],
        reason=s.reason,
    )
