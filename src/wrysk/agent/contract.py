from enum import StrEnum
from typing import Annotated, Literal

from pydantic import ConfigDict, Field

from wrysk.agent.offer import Offer
from wrysk.domain.decisions import PricedDecision
from wrysk.domain.economics import Action
from wrysk.schema import Frozen


class PaymentMethod(StrEnum):
    COD = "COD"
    PREPAID = "PREPAID"


class AgentRequest(Frozen):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    payment_method: PaymentMethod
    address: Annotated[str, Field(min_length=1, max_length=500)]
    phone: Annotated[str, Field(pattern=r"^\+[1-9]\d{7,14}$")]
    buyer_reply: Annotated[str, Field(min_length=1, max_length=1_000)] | None = None


class Tool(StrEnum):
    CHECK_ADDRESS = "check_address"
    NEGOTIATE_PREPAID = "negotiate_prepaid"
    CREATE_PAYMENT_LINK = "create_payment_link"


class AddressProblem(StrEnum):
    NO_HOUSE_NUMBER = "NO_HOUSE_NUMBER"
    NO_AREA = "NO_AREA"
    NO_CITY = "NO_CITY"
    NO_PINCODE = "NO_PINCODE"
    NOT_ON_MAP = "NOT_ON_MAP"


class BuyerAnswer(StrEnum):
    AGREED = "AGREED"
    DECLINED = "DECLINED"
    UNCLEAR = "UNCLEAR"


class Rule(StrEnum):
    ALREADY_DONE = "ALREADY_DONE"
    ORDER_ALREADY_PAID = "ORDER_ALREADY_PAID"
    RISK_TOO_LOW = "RISK_TOO_LOW"
    NO_PROFITABLE_DISCOUNT = "NO_PROFITABLE_DISCOUNT"
    BUYER_HAS_NOT_AGREED = "BUYER_HAS_NOT_AGREED"
    ADDRESS_NOT_VERIFIED = "ADDRESS_NOT_VERIFIED"


class AddressChecked(Frozen):
    kind: Literal["address_checked"] = "address_checked"
    verified: bool
    problems: tuple[AddressProblem, ...]


class OfferSent(Frozen):
    kind: Literal["offer_sent"] = "offer_sent"
    message: str


class ReplyRead(Frozen):
    kind: Literal["reply_read"] = "reply_read"
    answer: BuyerAnswer
    follow_up: str | None


class LinkCreated(Frozen):
    kind: Literal["link_created"] = "link_created"
    link_id: str
    url: str
    amount_paise: int


class Refused(Frozen):
    kind: Literal["refused"] = "refused"
    rule: Rule


class Failed(Frozen):
    kind: Literal["failed"] = "failed"
    error: str


type ToolResult = Annotated[
    AddressChecked | OfferSent | ReplyRead | LinkCreated | Refused | Failed,
    Field(discriminator="kind"),
]


class Step(Frozen):
    tool: Tool
    result: ToolResult
    reasoning: str


class NextStep(StrEnum):
    DISPATCH = "DISPATCH"
    VERIFY_OTP = "VERIFY_OTP"
    REQUEST_PREPAYMENT = "REQUEST_PREPAYMENT"
    AWAIT_BUYER_REPLY = "AWAIT_BUYER_REPLY"
    AWAIT_PAYMENT = "AWAIT_PAYMENT"
    REVIEW = "REVIEW"


class Ending(StrEnum):
    FINISHED = "FINISHED"
    TOOL_LIMIT = "TOOL_LIMIT"
    MODEL_STOPPED_EARLY = "MODEL_STOPPED_EARLY"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"


class Recovery(Frozen):
    planned_action: Action
    planned_contribution: float
    current_action: Action
    current_contribution: float


class AgentRun(Frozen):
    run_id: str
    decision: PricedDecision
    offer: Offer | None
    steps: tuple[Step, ...]
    ending: Ending
    next_step: NextStep
    recovery: Recovery
