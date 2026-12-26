import json
from dataclasses import dataclass, field

from wrysk.agent.contract import (
    AddressChecked,
    AgentRequest,
    BuyerAnswer,
    LinkCreated,
    NextStep,
    OfferSent,
    PaymentMethod,
    Recovery,
    Refused,
    ReplyRead,
    Rule,
    Step,
    Tool,
)
from wrysk.agent.offer import Offer
from wrysk.domain.decisions import PricedDecision, Signal
from wrysk.domain.economics import Action, MerchantEconomics
from wrysk.domain.orders import Order
from wrysk.schema import Frozen

FIRST_STEP = {
    Action.COD: NextStep.DISPATCH,
    Action.OTP: NextStep.VERIFY_OTP,
    Action.PREPAID: NextStep.REQUEST_PREPAYMENT,
}


class RuleBrokenError(Exception):
    def __init__(self, rule: Rule) -> None:
        super().__init__(rule)
        self.rule = rule


@dataclass(slots=True)
class Case:
    order: Order
    request: AgentRequest
    decision: PricedDecision
    offer: Offer | None
    steps: list[Step] = field(default_factory=list)

    def briefing(self) -> str:
        facts = {
            "order_value_inr": self.order.order_value,
            "payment_method": self.request.payment_method,
            "chance_of_return_on_cash_delivery": f"{self.decision.probabilities.cod_rto:.0%}",
            "delivery_address": self.request.address,
            "buyer_reply": self.request.buyer_reply,
        }
        return json.dumps(facts, ensure_ascii=False)

    def require_first_use(self, tool: Tool) -> None:
        if self._was_tried(tool):
            raise RuleBrokenError(Rule.ALREADY_DONE)

    def offer_for_buyer(self) -> Offer:
        if self.request.payment_method is PaymentMethod.PREPAID:
            raise RuleBrokenError(Rule.ORDER_ALREADY_PAID)
        if Signal.HIGH_COD_RTO_RISK not in self.decision.signals:
            raise RuleBrokenError(Rule.RISK_TOO_LOW)
        if self.offer is None:
            raise RuleBrokenError(Rule.NO_PROFITABLE_DISCOUNT)
        return self.offer

    def agreed_offer(self) -> Offer:
        if self.offer is None or not self._buyer_agreed:
            raise RuleBrokenError(Rule.BUYER_HAS_NOT_AGREED)
        if not self._address_is_verified:
            raise RuleBrokenError(Rule.ADDRESS_NOT_VERIFIED)
        return self.offer

    @property
    def next_step(self) -> NextStep:
        if self._was_tried(Tool.CHECK_ADDRESS) and not self._address_is_verified:
            return NextStep.REVIEW
        if self._result(LinkCreated):
            return NextStep.AWAIT_PAYMENT
        if self._buyer_agreed:
            return NextStep.REVIEW
        if self._result(OfferSent) or self._buyer_answer is BuyerAnswer.UNCLEAR:
            return NextStep.AWAIT_BUYER_REPLY
        if self.request.payment_method is PaymentMethod.PREPAID:
            return NextStep.DISPATCH
        return FIRST_STEP[self._current_action]

    def recovery(self, merchant: MerchantEconomics) -> Recovery:
        planned, current = self.decision.action, self._current_action
        contributions = self.decision.expected_contributions
        if self.offer and self._result(LinkCreated):
            contributions = self.decision.probabilities.contributions(
                self.order.order_value,
                merchant.model_copy(update={"prepaid_discount_rate": self.offer.discount_rate}),
            )
        return Recovery(
            planned_action=planned,
            planned_contribution=self.decision.expected_contributions[planned],
            current_action=current,
            current_contribution=contributions[current],
        )

    @property
    def _current_action(self) -> Action:
        if self._result(LinkCreated):
            return Action.PREPAID
        if self._buyer_answer is BuyerAnswer.DECLINED:
            contributions = self.decision.expected_contributions
            return max((Action.OTP, Action.COD), key=lambda action: contributions[action])
        return self.decision.action

    @property
    def _address_is_verified(self) -> bool:
        checked = self._result(AddressChecked)
        return checked is not None and checked.verified

    @property
    def _buyer_answer(self) -> BuyerAnswer | None:
        reply = self._result(ReplyRead)
        return reply.answer if reply else None

    @property
    def _buyer_agreed(self) -> bool:
        return self._buyer_answer is BuyerAnswer.AGREED

    def _was_tried(self, tool: Tool) -> bool:
        return any(
            step.tool is tool and not isinstance(step.result, Refused) for step in self.steps
        )

    def _result[Kind: Frozen](self, kind: type[Kind]) -> Kind | None:
        return next((step.result for step in self.steps if isinstance(step.result, kind)), None)
