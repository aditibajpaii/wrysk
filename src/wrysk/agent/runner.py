from collections.abc import Iterable
from dataclasses import dataclass
from uuid import uuid4

from anthropic import AnthropicError
from anthropic.types.beta import (
    BetaContentBlock,
    BetaMessageParam,
    BetaToolParam,
    BetaToolResultBlockParam,
)

from wrysk.agent.audit_log import AuditLog
from wrysk.agent.case import Case
from wrysk.agent.contract import AgentRequest, AgentRun, Ending, Failed, Refused, Step, Tool
from wrysk.agent.offer import best_offer
from wrysk.agent.readers import FALLBACK_BETA
from wrysk.agent.records import DecisionRecord, StepRecord
from wrysk.agent.toolbox import Toolbox
from wrysk.domain.orders import Order
from wrysk.engine import DecisionEngine

MODEL = "claude-sonnet-5-6"
MAX_TOOL_CALLS = 5

INSTRUCTIONS = """\
You handle one online order in India before it ships. The shop has already priced it. Your job is \
to raise the chance that the parcel is accepted and paid for.

You can check the delivery address, offer the buyer a discount for paying online now, and create \
the payment link once the buyer agrees. Use what this order needs and nothing more. An address \
that looks incomplete is worth checking, and a payment link needs a checked address first, because \
a paid order that cannot be delivered is worse than no payment. The discount offer is for risky \
cash-on-delivery orders.

The shop's code sets the discount, writes the messages and refuses any step the facts do not \
allow. A refusal names the broken rule. Try that step again only after another step has met the \
rule, and otherwise carry on without it. You have five tool calls. When you are done, say in one \
sentence what happened. The shop acts on the tool results, not on your sentence.\
"""

DESCRIPTIONS = {
    Tool.CHECK_ADDRESS: (
        "Check that a courier can find the delivery address. Returns the problems found."
    ),
    Tool.NEGOTIATE_PREPAID: (
        "Send the buyer the shop's discount offer on WhatsApp. If the buyer has already replied, "
        "read that reply instead and return AGREED, DECLINED or UNCLEAR."
    ),
    Tool.CREATE_PAYMENT_LINK: (
        "Create the payment link at the offered price. Works after the buyer has agreed and the "
        "address is verified."
    ),
}
TOOLS: list[BetaToolParam] = [
    {
        "name": tool,
        "description": description,
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    }
    for tool, description in DESCRIPTIONS.items()
]


@dataclass(frozen=True, slots=True)
class Agent:
    engine: DecisionEngine
    toolbox: Toolbox
    audit: AuditLog

    @property
    def is_connected(self) -> bool:
        claude = self.toolbox.claude
        return any((claude.api_key, claude.auth_token, claude.credentials))

    def run(self, order: Order, request: AgentRequest) -> AgentRun:
        merchant = self.engine.config.merchant_economics
        [decision] = self.engine.price_all([order])
        case = Case(order, request, decision, offer=best_offer(order, decision, merchant))
        run_id = uuid4().hex
        self.audit.append(DecisionRecord(run_id=run_id, order=order, decision=decision))
        ending = self._work_on(case, run_id)
        return AgentRun(
            run_id=run_id,
            decision=decision,
            offer=case.offer,
            steps=tuple(case.steps),
            ending=ending,
            next_step=case.next_step,
            recovery=case.recovery(merchant),
        )

    def _work_on(self, case: Case, run_id: str) -> Ending:
        messages: list[BetaMessageParam] = [{"role": "user", "content": case.briefing()}]
        while len(case.steps) < MAX_TOOL_CALLS:
            try:
                response = self.toolbox.claude.beta.messages.create(
                    model=MODEL,
                    max_tokens=8_192,
                    system=INSTRUCTIONS,
                    messages=messages,
                    tools=TOOLS,
                    thinking={"type": "adaptive", "display": "summarized"},
                    output_config={"effort": "medium"},
                    betas=[FALLBACK_BETA],
                    fallbacks="default",
                )
            except AnthropicError:
                return Ending.MODEL_UNAVAILABLE
            if response.stop_reason == "end_turn":
                return Ending.FINISHED
            if response.stop_reason != "tool_use":
                return Ending.MODEL_STOPPED_EARLY
            messages.append({"role": "assistant", "content": response.content})
            messages.append(
                {"role": "user", "content": self._take_steps(case, run_id, response.content)}
            )
        return Ending.TOOL_LIMIT

    def _take_steps(
        self, case: Case, run_id: str, content: Iterable[BetaContentBlock]
    ) -> list[BetaToolResultBlockParam]:
        blocks = list(content)
        reasoning = "\n".join(block.thinking for block in blocks if block.type == "thinking")
        calls = [block for block in blocks if block.type == "tool_use"]
        results: list[BetaToolResultBlockParam] = []
        for call in calls[: MAX_TOOL_CALLS - len(case.steps)]:
            tool = Tool(call.name)
            result = self.toolbox.use(tool, case)
            case.steps.append(Step(tool=tool, result=result, reasoning=reasoning))
            self.audit.append(StepRecord(run_id=run_id, tool=tool, result=result))
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": call.id,
                    "content": result.model_dump_json(),
                    "is_error": isinstance(result, Refused | Failed),
                }
            )
        return results
