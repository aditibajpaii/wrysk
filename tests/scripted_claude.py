import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

import httpx2
from anthropic import Anthropic

GOOD_PARTS = {
    "house": "Flat 12",
    "area": "Karol Bagh",
    "city": "New Delhi",
    "pincode": "110005",
}


@dataclass
class ScriptedClaude:
    turns: Iterable[Sequence[str] | httpx2.Response]
    parts: dict[str, str | None] = field(default_factory=lambda: dict(GOOD_PARTS))
    answer: str = "AGREED"
    reader_stop_reason: str = "end_turn"
    requests: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._remaining_turns = iter(self.turns)

    def client(self) -> Anthropic:
        transport = httpx2.MockTransport(self._respond)
        return Anthropic(
            api_key="test", max_retries=0, http_client=httpx2.Client(transport=transport)
        )

    def _respond(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.requests.append(body)
        if "tools" in body:
            return self._take_turn()
        wants_parts = "pincode" in body["output_config"]["format"]["schema"]["properties"]
        answer = self.parts if wants_parts else {"answer": self.answer}
        return message([{"type": "text", "text": json.dumps(answer)}], self.reader_stop_reason)

    def _take_turn(self) -> httpx2.Response:
        turn = next(self._remaining_turns, ())
        if isinstance(turn, httpx2.Response):
            return turn
        calls = [
            {"type": "tool_use", "id": f"toolu_{number}", "name": tool, "input": {}}
            for number, tool in enumerate(turn)
        ]
        thinking = {"type": "thinking", "thinking": "Looking at the order.", "signature": "s1g"}
        return message([thinking, *calls], "tool_use" if calls else "end_turn")


def message(content: list[dict[str, Any]], stop_reason: str) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-test",
            "content": content,
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        },
    )
