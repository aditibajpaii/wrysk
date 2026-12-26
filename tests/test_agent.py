from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import astuple, dataclass, field
from pathlib import Path
from typing import override
from unittest.mock import create_autospec

import httpx2
import numpy as np
import pandas as pd
import pytest
from scripted_claude import GOOD_PARTS, ScriptedClaude, message

from wrysk.agent.audit_log import AuditLog
from wrysk.agent.contract import (
    AddressChecked,
    AddressProblem,
    AgentRequest,
    AgentRun,
    Ending,
    Failed,
    LinkCreated,
    NextStep,
    OfferSent,
    Refused,
    ReplyRead,
    Rule,
    Tool,
)
from wrysk.agent.ports import Geocoder, PaymentLink, Services
from wrysk.agent.runner import Agent
from wrysk.agent.toolbox import Toolbox
from wrysk.domain.economics import Action, Column
from wrysk.domain.orders import Order
from wrysk.domain.outcomes import OutcomeProbabilities
from wrysk.domain.policy import PolicyConfig
from wrysk.engine import DecisionEngine
from wrysk.integrations.simulated import SimulatedMap, SimulatedMessenger, SimulatedPaymentLinks
from wrysk.learning.models import OutcomeModels

CHECK, ASK, LINK = Tool.CHECK_ADDRESS, Tool.NEGOTIATE_PREPAID, Tool.CREATE_PAYMENT_LINK
ADDRESS = "Flat 12, Karol Bagh, New Delhi 110005"
PHONE = "+919876543210"

RISKY = OutcomeProbabilities(0.60, 0.90, 0.30, 0.54, 0.05)
SAFE = OutcomeProbabilities(0.40, 0.90, 0.30, 0.54, 0.05)
PREPAID_LOSES_MONEY = OutcomeProbabilities(0.60, 0.90, 0.30, 0.40, 0.05)
PREPAID_IS_PLANNED = OutcomeProbabilities(0.60, 0.90, 0.30, 0.90, 0.05)


class Outbox(SimulatedMessenger):
    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    @override
    def send(self, phone: str, text: str) -> None:
        self.sent.append((phone, text))


class Till(SimulatedPaymentLinks):
    def __init__(self) -> None:
        self.links: list[tuple[str, int, str]] = []

    @override
    def create(self, order_id: str, amount_paise: int, phone: str) -> PaymentLink:
        self.links.append((order_id, amount_paise, phone))
        return super().create(order_id, amount_paise, phone)


class UnreachableMap(Geocoder):
    @override
    def pincode_of(self, address: str) -> str | None:
        raise httpx2.ConnectError("unreachable")


@dataclass
class Shop:
    config: PolicyConfig
    order: Order
    audit: AuditLog
    outbox: Outbox = field(default_factory=Outbox)
    till: Till = field(default_factory=Till)

    def agent(
        self,
        claude: ScriptedClaude,
        probabilities: OutcomeProbabilities[float] = RISKY,
        geocoder: Geocoder | None = None,
    ) -> Agent:
        def predict(orders: pd.DataFrame) -> OutcomeProbabilities[Column]:
            return OutcomeProbabilities(
                *(np.full(len(orders), value) for value in astuple(probabilities))
            )

        models = create_autospec(OutcomeModels, instance=True)
        models.predict.side_effect = predict
        services = Services(geocoder or SimulatedMap(), self.outbox, self.till)
        return Agent(
            DecisionEngine(models, self.config), Toolbox(claude.client(), services), self.audit
        )


@pytest.fixture
def shop(config: PolicyConfig, orders: list[Order], tmp_path: Path) -> Shop:
    order = orders[0].model_copy(update={"order_value": 2_000.0})
    return Shop(config, order, AuditLog(tmp_path / "audit.db"))


def request(reply: str | None = None, payment_method: str = "COD") -> AgentRequest:
    return AgentRequest.model_validate(
        {
            "payment_method": payment_method,
            "address": ADDRESS,
            "phone": PHONE,
            "buyer_reply": reply,
        }
    )


@pytest.mark.parametrize(
    "turns",
    [
        pytest.param([[CHECK], [ASK], [LINK]], id="in the right order"),
        pytest.param([[ASK], [LINK], [CHECK], [LINK]], id="link refused before the address check"),
    ],
)
def test_an_agreed_offer_becomes_one_payment_link_at_the_offered_price(
    shop: Shop, turns: list[list[str]]
) -> None:
    run = shop.agent(ScriptedClaude(turns)).run(shop.order, request("haan bhej do"))

    assert run.offer is not None
    assert 0.0 < run.offer.discount_rate <= shop.config.merchant_economics.prepaid_discount_rate
    assert shop.till.links == [(shop.order.order_id, run.offer.price_paise, PHONE)]
    assert run.offer.price_paise == round(200_000 * (1 - run.offer.discount_rate))
    assert run.next_step is NextStep.AWAIT_PAYMENT
    assert run.ending is Ending.FINISHED


@pytest.mark.parametrize(
    ("turns", "reply", "claude_reads", "rule", "next_step"),
    [
        pytest.param(
            [[CHECK], [LINK]],
            None,
            {},
            Rule.BUYER_HAS_NOT_AGREED,
            NextStep.VERIFY_OTP,
            id="buyer was never asked",
        ),
        pytest.param(
            [[CHECK], [ASK], [LINK]],
            None,
            {},
            Rule.BUYER_HAS_NOT_AGREED,
            NextStep.AWAIT_BUYER_REPLY,
            id="buyer has not replied",
        ),
        pytest.param(
            [[CHECK], [ASK], [LINK]],
            "nahi",
            {"answer": "DECLINED"},
            Rule.BUYER_HAS_NOT_AGREED,
            NextStep.VERIFY_OTP,
            id="buyer said no",
        ),
        pytest.param(
            [[CHECK], [ASK], [LINK]],
            "10% doge?",
            {"answer": "UNCLEAR"},
            Rule.BUYER_HAS_NOT_AGREED,
            NextStep.AWAIT_BUYER_REPLY,
            id="buyer wants more",
        ),
        pytest.param(
            [[ASK], [LINK]],
            "haan",
            {},
            Rule.ADDRESS_NOT_VERIFIED,
            NextStep.REVIEW,
            id="address was never checked",
        ),
        pytest.param(
            [[CHECK], [ASK], [LINK]],
            "haan",
            {"parts": {**GOOD_PARTS, "house": None}},
            Rule.ADDRESS_NOT_VERIFIED,
            NextStep.REVIEW,
            id="address is incomplete",
        ),
        pytest.param(
            [[CHECK], [ASK], [LINK]],
            "haan",
            {"reader_stop_reason": "refusal"},
            Rule.BUYER_HAS_NOT_AGREED,
            NextStep.REVIEW,
            id="claude could not read the address or the reply",
        ),
    ],
)
def test_a_payment_link_needs_a_yes_and_a_verified_address(
    shop: Shop,
    turns: list[list[str]],
    reply: str | None,
    claude_reads: dict,
    rule: Rule,
    next_step: NextStep,
) -> None:
    run = shop.agent(ScriptedClaude(turns, **claude_reads)).run(shop.order, request(reply))

    assert shop.till.links == []
    assert run.steps[-1].result == Refused(rule=rule)
    assert run.next_step is next_step


@pytest.mark.parametrize(
    ("probabilities", "payment_method", "rule", "next_step"),
    [
        (RISKY, "PREPAID", Rule.ORDER_ALREADY_PAID, NextStep.DISPATCH),
        (SAFE, "COD", Rule.RISK_TOO_LOW, NextStep.VERIFY_OTP),
        (PREPAID_LOSES_MONEY, "COD", Rule.NO_PROFITABLE_DISCOUNT, NextStep.VERIFY_OTP),
    ],
)
def test_a_buyer_is_only_messaged_when_an_offer_makes_sense(
    shop: Shop,
    probabilities: OutcomeProbabilities[float],
    payment_method: str,
    rule: Rule,
    next_step: NextStep,
) -> None:
    agent = shop.agent(ScriptedClaude([[ASK]]), probabilities)

    run = agent.run(shop.order, request(payment_method=payment_method))

    assert shop.outbox.sent == []
    assert [step.result for step in run.steps] == [Refused(rule=rule)]
    assert run.next_step is next_step


def test_many_calls_at_once_share_one_limit_and_message_the_buyer_once(shop: Shop) -> None:
    run = shop.agent(ScriptedClaude([[ASK] * 12])).run(shop.order, request())

    assert run.offer is not None
    [(phone, text)] = shop.outbox.sent
    assert phone == PHONE
    assert f"₹{run.offer.price_paise / 100:,.2f}" in text
    assert "₹2,000.00" in text
    assert [step.result for step in run.steps] == [
        OfferSent(message=text),
        *[Refused(rule=Rule.ALREADY_DONE)] * 4,
    ]
    assert run.ending is Ending.TOOL_LIMIT
    assert run.next_step is NextStep.AWAIT_BUYER_REPLY


def test_an_unclear_reply_is_asked_again(shop: Shop) -> None:
    claude = ScriptedClaude([[ASK]], answer="UNCLEAR")

    run = shop.agent(claude).run(shop.order, request("kaun?"))

    [step] = run.steps
    assert isinstance(step.result, ReplyRead)
    assert shop.outbox.sent == [(PHONE, step.result.follow_up)]


def test_a_crashed_address_check_sends_the_order_to_a_person(shop: Shop) -> None:
    agent = shop.agent(ScriptedClaude([[CHECK]]), geocoder=UnreachableMap())

    run = agent.run(shop.order, request())

    assert [step.result for step in run.steps] == [Failed(error="ConnectError")]
    assert run.next_step is NextStep.REVIEW


@pytest.mark.parametrize(
    ("turn", "ending"),
    [
        (httpx2.Response(500), Ending.MODEL_UNAVAILABLE),
        (message([], "refusal"), Ending.MODEL_STOPPED_EARLY),
        (
            message([{"type": "tool_use", "id": "t", "name": ASK, "input": {}}], "max_tokens"),
            Ending.MODEL_STOPPED_EARLY,
        ),
    ],
)
def test_without_claude_the_planned_action_stands(
    shop: Shop, turn: httpx2.Response, ending: Ending
) -> None:
    run = shop.agent(ScriptedClaude([turn])).run(shop.order, request())

    assert run.ending is ending
    assert run.steps == ()
    assert run.next_step is NextStep.VERIFY_OTP


def test_each_turn_returns_claudes_words_unchanged_with_every_result(shop: Shop) -> None:
    claude = ScriptedClaude([[CHECK, ASK], [LINK]])

    shop.agent(claude).run(shop.order, request("haan"))

    turns = [body["messages"] for body in claude.requests if "tools" in body]
    question, answer, results = turns[1]
    assert question == turns[0][0]
    assert answer["content"] == [
        {"type": "thinking", "thinking": "Looking at the order.", "signature": "s1g"},
        {"type": "tool_use", "id": "toolu_0", "name": CHECK, "input": {}},
        {"type": "tool_use", "id": "toolu_1", "name": ASK, "input": {}},
    ]
    assert [result["tool_use_id"] for result in results["content"]] == ["toolu_0", "toolu_1"]
    assert turns[2][:3] == turns[1]


def test_private_details_stay_out_of_the_log_and_the_phone_stays_with_the_shop(
    shop: Shop, tmp_path: Path
) -> None:
    claude = ScriptedClaude([[CHECK], [ASK], [LINK]])

    shop.agent(claude).run(shop.order, request("haan, main Ravi"))

    log = (tmp_path / "audit.db").read_bytes().decode(errors="replace")
    assert shop.order.order_id in log
    assert not [detail for detail in ("Karol", PHONE[1:], "Ravi") if detail in log]
    assert not [body for body in claude.requests if PHONE[1:] in str(body)]


@pytest.mark.parametrize(
    ("probabilities", "planned", "gains"),
    [(RISKY, Action.OTP, True), (PREPAID_IS_PLANNED, Action.PREPAID, False)],
)
def test_the_agent_only_claims_money_the_plan_would_not_have_made(
    shop: Shop, probabilities: OutcomeProbabilities[float], planned: Action, gains: bool
) -> None:
    claude = ScriptedClaude([[CHECK], [ASK], [LINK]])

    run = shop.agent(claude, probabilities).run(shop.order, request("haan"))

    assert any(isinstance(step.result, LinkCreated) for step in run.steps)
    assert run.recovery.planned_action is planned
    assert run.recovery.current_action is Action.PREPAID
    gained = run.recovery.current_contribution - run.recovery.planned_contribution
    assert 0.0 < gained < 1.0 if gains else gained == 0.0


def test_a_buyer_who_refuses_to_pay_online_is_not_asked_again(shop: Shop) -> None:
    claude = ScriptedClaude([[CHECK], [ASK]], answer="DECLINED")

    run = shop.agent(claude, PREPAID_IS_PLANNED).run(shop.order, request("nahi"))

    assert run.recovery.planned_action is Action.PREPAID
    assert run.next_step is NextStep.VERIFY_OTP
    assert run.recovery.current_action is Action.OTP
    assert run.recovery.current_contribution == run.decision.expected_contributions[Action.OTP]


def test_runs_at_the_same_time_keep_their_steps_apart(shop: Shop) -> None:
    def work(turns: list[list[str]]) -> Callable[[], AgentRun]:
        agent = shop.agent(ScriptedClaude(turns))
        return lambda: agent.run(shop.order, request())

    jobs = [work([[CHECK]]), work([[ASK]])]
    with ThreadPoolExecutor() as pool:
        checked, asked = (future.result() for future in [pool.submit(job) for job in jobs])

    assert [type(step.result) for step in checked.steps] == [AddressChecked]
    assert [type(step.result) for step in asked.steps] == [OfferSent]


@pytest.mark.parametrize(
    ("address", "parts", "problems"),
    [
        (ADDRESS, {}, ()),
        ("Flat 12, Karol Bagh, New Delhi 110 005", {}, ()),
        (
            "near the temple, Karol Bagh, New Delhi 110005",
            {"house": "near the temple"},
            (AddressProblem.NO_HOUSE_NUMBER,),
        ),
        (
            "Karol Bagh, New Delhi 110005",
            {"house": "110005"},
            (AddressProblem.NO_HOUSE_NUMBER,),
        ),
        ("Flat 12, Karol Bagh, New Delhi", {}, (AddressProblem.NO_PINCODE,)),
        ("Flat 12, Karol Bagh, New Delhi", {"pincode": None}, (AddressProblem.NO_PINCODE,)),
        ("Flat 12, Karol Bagh, New Delhi 12", {"pincode": "12"}, (AddressProblem.NO_PINCODE,)),
        ("Flat 12, New Delhi 110005", {}, (AddressProblem.NO_AREA,)),
        ("Flat 12, Karol Bagh 110005", {}, (AddressProblem.NO_CITY,)),
        (
            "Flat 12, Karol Bagh, New Delhi 010005",
            {"pincode": "010005"},
            (AddressProblem.NO_PINCODE,),
        ),
    ],
)
def test_an_address_counts_only_what_the_buyer_wrote(
    shop: Shop, address: str, parts: dict, problems: tuple[AddressProblem, ...]
) -> None:
    claude = ScriptedClaude([[CHECK]], parts=GOOD_PARTS | parts)
    details = request().model_copy(update={"address": address})

    run = shop.agent(claude).run(shop.order, details)

    assert run.steps[0].result == AddressChecked(verified=not problems, problems=problems)


def test_an_address_the_map_places_elsewhere_is_not_verified(shop: Shop) -> None:
    class OtherTown(Geocoder):
        @override
        def pincode_of(self, address: str) -> str | None:
            return "400001"

    run = shop.agent(ScriptedClaude([[CHECK]]), geocoder=OtherTown()).run(shop.order, request())

    assert run.steps[0].result == AddressChecked(
        verified=False, problems=(AddressProblem.NOT_ON_MAP,)
    )
