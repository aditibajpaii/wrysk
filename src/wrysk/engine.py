from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import pandas as pd
from pydantic import ValidationError

from wrysk.domain.decisions import PricedDecision, ReviewDecision, price, send_to_review
from wrysk.domain.orders import Order
from wrysk.domain.outcomes import by_order
from wrysk.domain.policy import PolicyConfig
from wrysk.learning.models import OutcomeModels


@dataclass(frozen=True, slots=True)
class DecisionEngine:
    models: OutcomeModels
    config: PolicyConfig

    def decide(self, record: Mapping[str, object]) -> PricedDecision | ReviewDecision:
        try:
            order = Order.model_validate(record)
        except ValidationError as error:
            invalid = sorted({str(problem["loc"][0]) for problem in error.errors()})
            order_id = None if "order_id" in invalid else str(record["order_id"])
            return send_to_review(order_id, tuple(invalid), self.config)
        return self.price_all([order])[0]

    def price_all(self, orders: Sequence[Order]) -> list[PricedDecision]:
        predicted = self.models.predict(pd.DataFrame([order.model_dump() for order in orders]))
        return [
            price(order, probabilities, self.config)
            for order, probabilities in zip(orders, by_order(predicted), strict=True)
        ]
