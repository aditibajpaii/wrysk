from fastapi import APIRouter, HTTPException, status

from wrysk.agent.contract import AgentRequest, AgentRun
from wrysk.agent.offer import best_offer
from wrysk.api.backend import BackendDep, ErrorMessage
from wrysk.api.orders import OrderSummary
from wrysk.domain.decisions import Signal
from wrysk.schema import Frozen

MAX_CANDIDATES = 8

router = APIRouter(tags=["agent"])


class LiveServices(Frozen):
    geocoding: bool
    whatsapp: bool
    payments: bool


class AgentStatus(Frozen):
    connected: bool
    live: LiveServices
    candidates: list[OrderSummary]


@router.get("/agent")
def get_agent_status(backend: BackendDep) -> AgentStatus:
    book, settings = backend.book, backend.settings
    merchant = backend.engine.config.merchant_economics
    negotiable = [
        OrderSummary.of(book.orders[decision.order_id], decision)
        for decision in book.decisions.values()
        if Signal.HIGH_COD_RTO_RISK in decision.signals
        and best_offer(book.orders[decision.order_id], decision, merchant)
    ]
    return AgentStatus(
        connected=backend.agent.is_connected,
        live=LiveServices(
            geocoding=settings.live_geocode,
            whatsapp=settings.live_whatsapp,
            payments=settings.live_razorpay,
        ),
        candidates=negotiable[:MAX_CANDIDATES],
    )


@router.post(
    "/orders/{order_id}/agent-runs",
    responses={404: {"model": ErrorMessage}, 503: {"model": ErrorMessage}},
)
def run_agent(order_id: str, request: AgentRequest, backend: BackendDep) -> AgentRun:
    order = backend.find_order(order_id)
    if not backend.agent.is_connected:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The agent has no Claude credentials."
        )
    return backend.agent.run(order, request)
