from anthropic import Anthropic
from pydantic import BaseModel

from wrysk.agent.contract import BuyerAnswer

ADDRESS_MODEL = "claude-haiku-5-5"
REPLY_MODEL = "claude-sonnet-5-6"
FALLBACK_BETA = "server-side-fallback-2026-07-01"

ADDRESS_INSTRUCTIONS = """\
Split an Indian delivery address into its parts. Copy each part exactly as the buyer wrote it, and \
use null for a part the buyer left out. The house is the flat, house, plot or building number a \
courier would knock at. A landmark such as "near the temple" is not a house.\
"""

REPLY_INSTRUCTIONS = """\
A shop offered a buyer a discount for paying online now instead of paying cash on delivery. Read \
the buyer's reply, which may be in English, Hindi or a mix of both, and say how it answers the \
offer. AGREED means the buyer accepts the offer as it stands. DECLINED means the buyer turns it \
down. Anything else, such as a question, a condition or a request for a bigger discount, is \
UNCLEAR, because a wrong guess would send a payment request nobody agreed to.\
"""


class IncompleteAnswerError(RuntimeError):
    pass


class AddressParts(BaseModel):
    house: str | None
    area: str | None
    city: str | None
    pincode: str | None


class ReplyReading(BaseModel):
    answer: BuyerAnswer


def read_address(claude: Anthropic, address: str) -> AddressParts:
    response = claude.messages.parse(
        model=ADDRESS_MODEL,
        max_tokens=2_048,
        system=ADDRESS_INSTRUCTIONS,
        messages=[{"role": "user", "content": address}],
        output_config={"effort": "low"},
        output_format=AddressParts,
    )
    return _complete(response.parsed_output, response.stop_reason)


def read_reply(claude: Anthropic, offer: str, reply: str) -> BuyerAnswer:
    response = claude.beta.messages.parse(
        model=REPLY_MODEL,
        max_tokens=4_096,
        system=REPLY_INSTRUCTIONS,
        messages=[{"role": "user", "content": f"Offer: {offer}\n\nReply: {reply}"}],
        output_config={"effort": "medium"},
        output_format=ReplyReading,
        betas=[FALLBACK_BETA],
        fallbacks="default",
    )
    return _complete(response.parsed_output, response.stop_reason).answer


def _complete[Answer: BaseModel](answer: Answer | None, stop_reason: str | None) -> Answer:
    if answer is None or stop_reason != "end_turn":
        raise IncompleteAnswerError(f"Claude stopped with {stop_reason}.")
    return answer
