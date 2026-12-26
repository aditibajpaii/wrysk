from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Self

import httpx2
import pandas as pd
from anthropic import Anthropic
from fastapi import Depends, HTTPException, Request, status

from wrysk.agent.audit_log import AuditLog
from wrysk.agent.runner import Agent
from wrysk.agent.toolbox import Toolbox
from wrysk.data.dataset import Split
from wrysk.domain.decisions import PricedDecision
from wrysk.domain.orders import Order
from wrysk.engine import DecisionEngine
from wrysk.evaluation.held_out import Evaluation
from wrysk.evaluation.rate_cases import RateCaseReport
from wrysk.integrations.connect import connect_services
from wrysk.learning.leakage import LeakageReport
from wrysk.pipeline import load_engine
from wrysk.schema import Frozen
from wrysk.settings import Settings
from wrysk.workspace import Workspace, read_json


@dataclass(frozen=True, slots=True)
class OrderBook:
    orders: dict[str, Order]
    decisions: dict[str, PricedDecision]

    @classmethod
    def price(cls, orders: list[Order], engine: DecisionEngine) -> Self:
        return cls(
            orders={order.order_id: order for order in orders},
            decisions={decision.order_id: decision for decision in engine.price_all(orders)},
        )


@dataclass(frozen=True, slots=True)
class Backend:
    engine: DecisionEngine
    book: OrderBook
    evaluation: Evaluation
    leakage: LeakageReport
    rate_cases: RateCaseReport
    agent: Agent
    settings: Settings

    def find_order(self, order_id: str) -> Order:
        if order_id not in self.book.orders:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"There is no order {order_id}.")
        return self.book.orders[order_id]


def load_backend(workspace: Workspace, settings: Settings, http: httpx2.Client) -> Backend:
    engine = load_engine(workspace)
    key = settings.anthropic_api_key
    claude = Anthropic(api_key=key.get_secret_value() if key else None, timeout=60.0)
    toolbox = Toolbox(claude, connect_services(settings, http))
    return Backend(
        engine=engine,
        book=OrderBook.price(_held_out_orders(workspace.orders), engine),
        evaluation=read_json(workspace.evaluation, Evaluation),
        leakage=read_json(workspace.leakage, LeakageReport),
        rate_cases=read_json(workspace.rate_cases, RateCaseReport),
        agent=Agent(engine, toolbox, AuditLog(workspace.audit_log)),
        settings=settings,
    )


def _held_out_orders(path: Path) -> list[Order]:
    rows = pd.read_csv(path)
    held_out = rows[rows["split"] == Split.TEST].to_dict("records")
    return [Order.model_validate(row) for row in held_out]


class ErrorMessage(Frozen):
    detail: str


def get_backend(request: Request) -> Backend:
    return request.state.backend


BackendDep = Annotated[Backend, Depends(get_backend)]
