import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest
from typer.testing import CliRunner

from wrysk import cli
from wrysk.agent.audit_log import AuditLog, TamperedLogError
from wrysk.agent.records import DecisionRecord, Replay, replay
from wrysk.domain.orders import Order
from wrysk.engine import DecisionEngine
from wrysk.workspace import Workspace


@pytest.fixture
def records(engine: DecisionEngine, orders: list[Order]) -> list[DecisionRecord]:
    return [
        DecisionRecord(run_id=f"run-{order.order_id}", order=order, decision=decision)
        for order, decision in zip(orders, engine.price_all(orders), strict=True)
    ][:40]


def test_writers_at_the_same_time_leave_one_unbroken_log(
    tmp_path: Path, records: list[DecisionRecord]
) -> None:
    path = tmp_path / "audit.db"
    with ThreadPoolExecutor(max_workers=20) as pool:
        list(pool.map(lambda record: AuditLog(path).append(record), records))

    logged = list(AuditLog(path))

    assert sorted(record.run_id for record in logged) == sorted(record.run_id for record in records)


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE audit SET record = replace(record, 'COD', 'OTP') WHERE id = 2",
        "DELETE FROM audit WHERE id = 2",
        "UPDATE audit SET seal = (SELECT seal FROM audit WHERE id = 1) WHERE id = 2",
    ],
)
def test_a_changed_record_is_found(
    tmp_path: Path, records: list[DecisionRecord], change: str
) -> None:
    path = tmp_path / "audit.db"
    log = AuditLog(path)
    for record in records[:3]:
        log.append(record)
    with closing(sqlite3.connect(path, autocommit=True)) as database:
        database.execute(change)

    with pytest.raises(TamperedLogError):
        list(log)


def test_a_replay_names_what_changed_since_the_decision(
    engine: DecisionEngine, records: list[DecisionRecord]
) -> None:
    record = records[0]
    decision = record.decision
    older = decision.versions.model_copy(update={"model": "outcome-models-v2"})
    old_models = decision.model_copy(update={"decision_id": "0" * 20, "versions": older})
    old_costs = decision.model_copy(
        update={"decision_id": "0" * 20, "config_version": "merchant-economics-v0"}
    )
    quiet_change = DecisionEngine(engine.models, engine.config.with_economics(packaging_cost=99.0))

    assert replay(record, engine) is Replay.MATCH
    assert replay(record.model_copy(update={"decision": old_models}), engine) is (
        Replay.VERSION_CHANGED
    )
    assert replay(record.model_copy(update={"decision": old_costs}), engine) is (
        Replay.CONFIG_CHANGED
    )
    assert replay(record, quiet_change) is Replay.MISMATCH


def test_verify_fails_on_a_decision_it_cannot_repeat(
    workspace: Workspace, records: list[DecisionRecord], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(workspace.audit_log.parent.parent)
    log = AuditLog(workspace.audit_log)
    log.append(records[0])
    assert CliRunner().invoke(cli.app, ["verify"]).exit_code == 0

    forged = records[1].decision.model_copy(update={"decision_id": "0" * 20})
    log.append(records[1].model_copy(update={"decision": forged}))

    assert CliRunner().invoke(cli.app, ["verify"]).exit_code == 1
