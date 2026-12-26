import json
from collections.abc import Iterator
from dataclasses import replace

import httpx2
import pytest
from conftest import ROOT, FreshRun
from fastapi.testclient import TestClient
from scripted_claude import ScriptedClaude

from wrysk.api.app import app
from wrysk.api.backend import Backend, get_backend, load_backend
from wrysk.domain.economics import Action
from wrysk.evaluation.policies import PolicyName
from wrysk.settings import Settings

AGENT_REQUEST = {
    "payment_method": "COD",
    "address": "Flat 12, Karol Bagh, New Delhi 110005",
    "phone": "+919876543210",
    "buyer_reply": None,
}


@pytest.fixture(scope="module")
def backend(fresh_run: FreshRun, tmp_path_factory: pytest.TempPathFactory) -> Iterator[Backend]:
    with pytest.MonkeyPatch.context() as environment, httpx2.Client() as http:
        for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
            environment.delenv(name, raising=False)
        environment.setenv("HOME", str(tmp_path_factory.mktemp("signed-out")))
        yield load_backend(fresh_run.workspace, Settings.model_construct(), http)


@pytest.fixture
def client(backend: Backend) -> Iterator[TestClient]:
    app.dependency_overrides[get_backend] = lambda: backend
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def order_id(backend: Backend) -> str:
    return next(iter(backend.book.orders))


@pytest.mark.parametrize("action", list(Action))
def test_the_order_list_holds_every_order_of_an_action_once(
    client: TestClient, fresh_run: FreshRun, action: Action
) -> None:
    expected = fresh_run.evaluation.policies[PolicyName.WRYSK].actions[action]
    seen: list[str] = []
    for offset in range(0, expected + 1, 100):
        query = {"action": action.value, "offset": offset, "limit": 100}
        page = client.get("/api/orders", params=query).json()
        assert page["total"] == expected
        assert {order["action"] for order in page["orders"]} <= {action}
        seen += [order["order_id"] for order in page["orders"]]

    assert len(seen) == len(set(seen)) == expected


def test_an_order_priced_again_gives_the_same_decision(client: TestClient, order_id: str) -> None:
    detail = client.get(f"/api/orders/{order_id}").json()

    assert client.post("/api/decisions", json=detail["order"]).json() == detail["decision"]


def test_an_impossible_order_is_sent_to_review(client: TestClient, order_id: str) -> None:
    order = client.get(f"/api/orders/{order_id}").json()["order"]

    response = client.post("/api/decisions", json=order | {"order_value": -1, "month": None})

    assert response.status_code == 200
    assert response.json()["kind"] == "review"
    assert response.json()["invalid_fields"] == ["month", "order_value"]


def test_an_unknown_order_is_not_found(client: TestClient) -> None:
    assert client.get("/api/orders/ORDER-X").status_code == 404
    assert client.post("/api/orders/ORDER-X/agent-runs", json=AGENT_REQUEST).status_code == 404


@pytest.mark.parametrize(
    "change", [{"phone": "98765"}, {"address": " "}, {"payment_method": "UPI"}, {"cod_rto": 0.1}]
)
def test_a_bad_agent_request_is_rejected(client: TestClient, order_id: str, change: dict) -> None:
    response = client.post(f"/api/orders/{order_id}/agent-runs", json=AGENT_REQUEST | change)

    assert response.status_code == 422


def test_the_agent_is_unavailable_without_credentials(client: TestClient, order_id: str) -> None:
    assert client.get("/api/agent").json()["connected"] is False
    response = client.post(f"/api/orders/{order_id}/agent-runs", json=AGENT_REQUEST)

    assert response.status_code == 503


def test_the_agent_can_be_run_on_every_order_the_page_suggests(
    client: TestClient, backend: Backend
) -> None:
    claude = ScriptedClaude([["negotiate_prepaid"], []] * 10)
    toolbox = replace(backend.agent.toolbox, claude=claude.client())
    connected = replace(backend, agent=replace(backend.agent, toolbox=toolbox))
    app.dependency_overrides[get_backend] = lambda: connected
    candidates = client.get("/api/agent").json()["candidates"]

    runs = [
        client.post(f"/api/orders/{order['order_id']}/agent-runs", json=AGENT_REQUEST).json()
        for order in candidates
    ]

    assert candidates
    assert {run["steps"][0]["result"]["kind"] for run in runs} == {"offer_sent"}
    assert {run["next_step"] for run in runs} == {"AWAIT_BUYER_REPLY"}


def test_cod_can_only_pay_above_the_smallest_profitable_order(client: TestClient) -> None:
    merchant = client.get("/api/economics").json()

    curve = client.post("/api/economics/break-even", json=merchant).json()

    smallest = curve["smallest_profitable_order"]
    assert all((p["cod_rto"] > 0) == (p["order_value"] > smallest) for p in curve["points"])
    unprofitable = client.post(
        "/api/economics/break-even", json=merchant | {"gross_margin_rate": 0}
    )
    assert unprofitable.json()["smallest_profitable_order"] is None


def test_the_web_app_is_built_from_the_current_api_description() -> None:
    assert json.loads((ROOT / "web" / "openapi.json").read_text()) == app.openapi()
