from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, TypeAdapter

from wrysk.agent.contract import Tool, ToolResult
from wrysk.domain.decisions import PricedDecision
from wrysk.domain.orders import Order
from wrysk.engine import DecisionEngine
from wrysk.schema import Frozen


class Record(Frozen):
    run_id: str
    recorded_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))


class DecisionRecord(Record):
    kind: Literal["decision"] = "decision"
    order: Order
    decision: PricedDecision


class StepRecord(Record):
    kind: Literal["step"] = "step"
    tool: Tool
    result: ToolResult


type AuditRecord = Annotated[DecisionRecord | StepRecord, Field(discriminator="kind")]

AUDIT_RECORD: TypeAdapter[AuditRecord] = TypeAdapter(AuditRecord)


class Replay(StrEnum):
    MATCH = "MATCH"
    VERSION_CHANGED = "VERSION_CHANGED"
    CONFIG_CHANGED = "CONFIG_CHANGED"
    MISMATCH = "MISMATCH"


def replay(record: DecisionRecord, engine: DecisionEngine) -> Replay:
    [again] = engine.price_all([record.order])
    if again.decision_id == record.decision.decision_id:
        return Replay.MATCH
    if again.versions != record.decision.versions:
        return Replay.VERSION_CHANGED
    if again.config_version != record.decision.config_version:
        return Replay.CONFIG_CHANGED
    return Replay.MISMATCH
