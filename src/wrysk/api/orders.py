from typing import Annotated, Self

from fastapi import APIRouter, Query
from pydantic import JsonValue

from wrysk.api.backend import BackendDep, ErrorMessage
from wrysk.domain.decisions import Decision, PricedDecision
from wrysk.domain.economics import Action
from wrysk.domain.orders import Order
from wrysk.schema import Frozen

router = APIRouter(tags=["orders"])


class OrderSummary(Frozen):
    order_id: str
    category: str
    order_value: float
    cod_rto: float
    action: Action
    expected_contribution: float

    @classmethod
    def of(cls, order: Order, decision: PricedDecision) -> Self:
        return cls(
            order_id=order.order_id,
            category=order.category,
            order_value=order.order_value,
            cod_rto=decision.probabilities.cod_rto,
            action=decision.action,
            expected_contribution=decision.expected_contributions[decision.action],
        )


class OrderPage(Frozen):
    total: int
    orders: list[OrderSummary]


class OrderDetail(Frozen):
    order: Order
    decision: PricedDecision


@router.get("/orders")
def list_orders(
    backend: BackendDep,
    action: Action | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> OrderPage:
    chosen = [
        decision
        for decision in backend.book.decisions.values()
        if action is None or decision.action is action
    ]
    return OrderPage(
        total=len(chosen),
        orders=[
            OrderSummary.of(backend.book.orders[decision.order_id], decision)
            for decision in chosen[offset : offset + limit]
        ],
    )


@router.get("/orders/{order_id}", responses={404: {"model": ErrorMessage}})
def get_order(order_id: str, backend: BackendDep) -> OrderDetail:
    return OrderDetail(
        order=backend.find_order(order_id), decision=backend.book.decisions[order_id]
    )


@router.post("/decisions")
def decide(record: dict[str, JsonValue], backend: BackendDep) -> Decision:
    return backend.engine.decide(record)
