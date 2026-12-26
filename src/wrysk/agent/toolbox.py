from dataclasses import dataclass

import httpx2
from anthropic import Anthropic, AnthropicError
from pydantic import ValidationError

from wrysk.agent.address import check_parts
from wrysk.agent.case import Case, RuleBrokenError
from wrysk.agent.contract import (
    AddressChecked,
    BuyerAnswer,
    Failed,
    LinkCreated,
    OfferSent,
    Refused,
    ReplyRead,
    Tool,
    ToolResult,
)
from wrysk.agent.offer import ASK_AGAIN, offer_message
from wrysk.agent.ports import Services
from wrysk.agent.readers import IncompleteAnswerError, read_address, read_reply

TOOL_ERRORS = (httpx2.HTTPError, AnthropicError, ValidationError, IncompleteAnswerError)


@dataclass(frozen=True, slots=True)
class Toolbox:
    claude: Anthropic
    services: Services

    def use(self, tool: Tool, case: Case) -> ToolResult:
        try:
            case.require_first_use(tool)
            match tool:
                case Tool.CHECK_ADDRESS:
                    return self._check_address(case)
                case Tool.NEGOTIATE_PREPAID:
                    return self._negotiate(case)
                case Tool.CREATE_PAYMENT_LINK:
                    return self._create_payment_link(case)
        except RuleBrokenError as broken:
            return Refused(rule=broken.rule)
        except TOOL_ERRORS as error:
            return Failed(error=type(error).__name__)

    def _check_address(self, case: Case) -> AddressChecked:
        written = case.request.address
        return check_parts(read_address(self.claude, written), written, self.services.geocoder)

    def _negotiate(self, case: Case) -> OfferSent | ReplyRead:
        offer = offer_message(case.order.order_id, case.offer_for_buyer())
        if case.request.buyer_reply is None:
            self.services.messenger.send(case.request.phone, offer)
            return OfferSent(message=offer)
        answer = read_reply(self.claude, offer, case.request.buyer_reply)
        if answer is not BuyerAnswer.UNCLEAR:
            return ReplyRead(answer=answer, follow_up=None)
        self.services.messenger.send(case.request.phone, ASK_AGAIN)
        return ReplyRead(answer=answer, follow_up=ASK_AGAIN)

    def _create_payment_link(self, case: Case) -> LinkCreated:
        offer = case.agreed_offer()
        link = self.services.payment_links.create(
            case.order.order_id, offer.price_paise, case.request.phone
        )
        return LinkCreated(link_id=link.link_id, url=link.url, amount_paise=offer.price_paise)
