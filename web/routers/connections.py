"""P0-2 Connections and P0-3 network intelligence."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Response

from web.deps import Me, Svc
from web.schemas import (
    ConnectionPath, ErrorEnvelope, IncomingRequest, RelationOut, SendRequestBody,
    SendRequestResult, SuggestionOut, UserSummary,
)
from web.serializers import to_suggestion_out, to_summary

router = APIRouter(tags=["connections"], responses={"default": {"model": ErrorEnvelope}})


# ------------------------------------------------------------- connections
@router.get("/connections", response_model=list[UserSummary])
def my_connections(me: Me, svc: Svc) -> list[UserSummary]:
    return [to_summary(u) for u in svc.connections_of(me)]


@router.get("/connections/mutual/{user_id}", response_model=list[UserSummary])
def mutual(user_id: int, me: Me, svc: Svc) -> list[UserSummary]:
    return [to_summary(u) for u in svc.mutual_with(me, user_id)]


@router.delete("/connections/{user_id}", status_code=204)
def remove_connection(user_id: int, me: Me, svc: Svc) -> Response:
    svc.remove_connection(me, user_id)
    return Response(status_code=204)


# ---------------------------------------------------------------- requests
@router.get("/requests/incoming", response_model=list[IncomingRequest])
def incoming(me: Me, svc: Svc) -> list[IncomingRequest]:
    return [IncomingRequest(user=to_summary(u), created_at=ts) for u, ts in svc.incoming_requests(me)]


@router.get("/requests/outgoing", response_model=list[UserSummary])
def outgoing(me: Me, svc: Svc) -> list[UserSummary]:
    return [to_summary(u) for u in svc.outgoing_requests(me)]


@router.post("/requests", status_code=201, response_model=SendRequestResult)
def send(body: SendRequestBody, me: Me, svc: Svc) -> SendRequestResult:
    outcome = svc.send_request(me, body.receiver_id)
    return SendRequestResult(outcome=outcome, relation=svc.relation(me, body.receiver_id))


@router.post("/requests/{sender_id}/accept", response_model=RelationOut)
def accept(sender_id: int, me: Me, svc: Svc) -> RelationOut:
    svc.accept_request(me, sender_id)
    return RelationOut(relation=svc.relation(me, sender_id))


@router.post("/requests/{sender_id}/reject", response_model=RelationOut)
def reject(sender_id: int, me: Me, svc: Svc) -> RelationOut:
    svc.reject_request(me, sender_id)
    return RelationOut(relation=svc.relation(me, sender_id))


@router.delete("/requests/{receiver_id}", status_code=204)
def cancel(receiver_id: int, me: Me, svc: Svc) -> Response:
    svc.cancel_request(me, receiver_id)
    return Response(status_code=204)


# ------------------------------------------------------- network intelligence
@router.get("/network/path/{user_id}", response_model=ConnectionPath)
def path(user_id: int, me: Me, svc: Svc) -> ConnectionPath:
    degree, label, chain = svc.connection_path(me, user_id)
    return ConnectionPath(degree=degree, label=label,
                          chain=None if chain is None else [to_summary(u) for u in chain])


@router.get("/network/suggestions", response_model=list[SuggestionOut])
def suggestions(me: Me, svc: Svc, limit: Annotated[int, Query(ge=1, le=30)] = 10) -> list[SuggestionOut]:
    return [to_suggestion_out(svc, s) for s in svc.suggestions(me, limit)]
