import json
from pathlib import Path
from unittest.mock import create_autospec

import numpy as np
import pandas as pd
import pytest
from conftest import ROOT, FreshRun

from wrysk.data.dataset import Dataset
from wrysk.data.world import OutcomeRates
from wrysk.domain.economics import Action
from wrysk.domain.outcomes import Outcome, OutcomeProbabilities
from wrysk.domain.policy import PolicyConfig
from wrysk.evaluation import rate_cases
from wrysk.evaluation.bootstrap import interval_95
from wrysk.evaluation.freeze import Thresholds
from wrysk.evaluation.held_out import evaluate
from wrysk.evaluation.policies import PolicyName
from wrysk.learning.models import OutcomeModel, OutcomeModels
from wrysk.workspace import Workspace, read_json

DELIVERED, RETURNED, NO_SALE = 350.0, -100.0, 0.0
DELIVERED_AT_DISCOUNT = 250.0


def _model_that_reads(column: str) -> OutcomeModel:
    model = create_autospec(OutcomeModel, instance=True)
    model.predict.side_effect = lambda orders: orders[column].to_numpy(dtype=float)
    return model


def test_four_orders_worked_out_by_hand(config: PolicyConfig) -> None:
    simple = config.with_economics(
        gross_margin_rate=0.4,
        forward_shipping_cost=50.0,
        reverse_shipping_cost=50.0,
        packaging_cost=0.0,
        other_fulfillment_cost=0.0,
        cod_fee_rate=0.0,
        cod_fee_flat=0.0,
        otp_verification_cost=0.0,
        prepaid_fee_rate=0.0,
        prepaid_fee_flat=0.0,
        prepaid_discount_rate=0.1,
        prepaid_refund_cost=0.0,
        inventory_damage_rate=0.0,
    )
    predicted = {
        Outcome.COD_RTO: [0, 1, 1, 0],
        Outcome.OTP_COMPLETION: [0, 0, 1, 0],
        Outcome.OTP_RTO: [0, 0, 0, 0],
        Outcome.PREPAID_CONVERSION: [0, 1, 0, 0],
        Outcome.PREPAID_FAILURE: [0, 0, 0, 0],
    }
    happened = {
        Outcome.COD_RTO: [0, 1, 0, 1],
        Outcome.OTP_COMPLETION: [1, 0, 0, 1],
        Outcome.OTP_RTO: [0, 0, 0, 1],
        Outcome.PREPAID_CONVERSION: [1, 1, 0, 1],
        Outcome.PREPAID_FAILURE: [0, 0, 0, 1],
    }
    orders = {"order_value": 1_000.0, "customer_id": ["A", "B", "C", "D"]}
    test = Dataset(
        observable=pd.DataFrame(predicted).assign(**orders),
        oracle=pd.DataFrame(happened | {f"p_{name}": values for name, values in happened.items()}),
    )
    models = OutcomeModels({outcome: _model_that_reads(outcome) for outcome in Outcome})
    averages = OutcomeProbabilities(
        cod_rto=np.full(4, 0.5),
        otp_completion=np.full(4, 0.5),
        otp_rto=np.zeros(4),
        prepaid_conversion=np.ones(4),
        prepaid_failure=np.zeros(4),
    )
    thresholds = Thresholds(
        risky=0.5, otp=0.5, validation_f1=0.0, validation_contribution_per_order=0.0
    )

    result = evaluate(models, averages, test, simple, thresholds)

    assert {name: policy.total_contribution for name, policy in result.policies.items()} == (
        pytest.approx(
            {
                PolicyName.ALWAYS_COD: DELIVERED + RETURNED + DELIVERED + RETURNED,
                PolicyName.ALWAYS_OTP: DELIVERED + NO_SALE + NO_SALE + RETURNED,
                PolicyName.ALWAYS_PREPAID: 2 * DELIVERED_AT_DISCOUNT + NO_SALE + RETURNED,
                PolicyName.RISK_THRESHOLD: DELIVERED + NO_SALE + NO_SALE + RETURNED,
                PolicyName.PRICE_RULE: 2 * DELIVERED_AT_DISCOUNT + NO_SALE + RETURNED,
                PolicyName.WRYSK: DELIVERED + DELIVERED_AT_DISCOUNT + NO_SALE + RETURNED,
            }
        )
    )
    wrysk = result.policies[PolicyName.WRYSK]
    assert wrysk.actions == {Action.COD: 2, Action.OTP: 1, Action.PREPAID: 1}
    assert wrysk.needless_interventions == 1
    assert wrysk.needless_intervention_cost == pytest.approx(DELIVERED - NO_SALE)
    assert (result.risk_model.precision, result.risk_model.recall) == (0.5, 0.5)
    assert result.best_simple_baseline is PolicyName.ALWAYS_COD
    assert result.versus_best_simple.improvement_per_order == pytest.approx(0.0)
    perfect = DELIVERED + DELIVERED_AT_DISCOUNT + DELIVERED + RETURNED
    assert result.with_hindsight.contribution_per_order == pytest.approx(perfect / 4)
    assert result.with_hindsight.regret_per_order == pytest.approx(DELIVERED / 4)


def test_the_interval_draws_customers_not_orders() -> None:
    differences = np.repeat([1.0, -1.0], 500)
    customers = pd.Series(np.repeat(["A", "B"], 500))

    interval = interval_95(differences, customers, seed=1)

    assert (interval.low, interval.high) == (-1.0, 1.0)


def _values(content: object, path: str = "") -> dict[str, object]:
    if isinstance(content, dict):
        items = content.items()
    elif isinstance(content, list):
        items = enumerate(content)
    else:
        return {path: content}
    return {
        inner_path: value
        for key, inner in items
        for inner_path, value in _values(inner, f"{path}/{key}").items()
    }


@pytest.mark.parametrize("name", ["evaluation", "leakage", "training"])
def test_a_fresh_run_reproduces_the_committed_results(fresh_run: FreshRun, name: str) -> None:
    fresh, committed = (
        _values(json.loads(Path(getattr(workspace, name)).read_text()))
        for workspace in (fresh_run.workspace, Workspace(ROOT))
    )

    assert fresh.keys() == committed.keys()
    for path, value in committed.items():
        is_exact = not isinstance(value, float)
        assert fresh[path] == (value if is_exact else pytest.approx(value, 1e-6, 1e-6)), path


def test_a_fresh_world_reproduces_the_committed_rate_case(
    config: PolicyConfig, monkeypatch: pytest.MonkeyPatch
) -> None:
    committed = read_json(Workspace(ROOT).rate_cases, rate_cases.RateCaseReport)
    monkeypatch.setattr(rate_cases, "SEEDS", [2027])
    monkeypatch.setattr(rate_cases, "RATE_CASES", {"published": OutcomeRates()})

    [fresh] = rate_cases.evaluate_rate_cases(config).cases.values()

    expected = committed.cases["published"].improvement_by_seed[2027]
    assert fresh.improvement_per_order == pytest.approx(expected, abs=1e-6)


def test_the_committed_rate_cases_match_the_settings_in_the_code() -> None:
    committed = read_json(Workspace(ROOT).rate_cases, rate_cases.RateCaseReport).cases

    assert {name: case.rates for name, case in committed.items()} == rate_cases.RATE_CASES
    assert all([*case.improvement_by_seed] == [*rate_cases.SEEDS] for case in committed.values())


def test_a_world_without_a_lead_is_not_won() -> None:
    leads = {2026: -1.0, 2027: 0.0, 2028: 0.5, 2029: 2.0}

    assert rate_cases.RateCase.model_construct(improvement_by_seed=leads).worlds_ahead == 2
