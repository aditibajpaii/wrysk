from typing import Annotated

import numpy as np
from numpy.typing import NDArray
from sklearn.metrics import f1_score, precision_score, recall_score

from wrysk.data.dataset import Dataset
from wrysk.domain.choices import Actions, best_actions, distribution, of_chosen
from wrysk.domain.economics import Action, ByAction, Column
from wrysk.domain.outcomes import Outcome, OutcomeProbabilities
from wrysk.domain.policy import PolicyConfig
from wrysk.evaluation.bootstrap import Interval, interval_95
from wrysk.evaluation.freeze import Thresholds
from wrysk.evaluation.policies import SIMPLE_BASELINES, ByPolicy, PolicyName, choose_actions
from wrysk.evaluation.sensitivity import Assumption, Scenario, sensitivity
from wrysk.learning.models import OutcomeModels
from wrysk.learning.scoring import ReliabilityBin, Scores, reliability, score
from wrysk.learning.training import examples
from wrysk.schema import Frozen, OneForEach
from wrysk.versions import Versions


class RiskModelResult(Frozen):
    threshold: float
    precision: float
    recall: float
    f1: float
    false_positives: int
    reliability: list[ReliabilityBin]


class OutcomeModelResult(Frozen):
    orders: int
    prevalence: float
    scores: Scores


class PolicyResult(Frozen):
    contribution_per_order: float
    total_contribution: float
    actions: ByAction[int]
    intervention_rate: float
    needless_interventions: int
    needless_intervention_cost: float


class Comparison(Frozen):
    baseline: PolicyName
    improvement_per_order: float
    interval_95: Interval


class UpperBound(Frozen):
    contribution_per_order: float
    wrysk_contribution_per_order: float
    regret_per_order: float
    actions: ByAction[int]


class Evaluation(Frozen):
    scope: str
    versions: Versions
    config_version: str
    test_orders: int
    risk_model: RiskModelResult
    outcome_models: Annotated[dict[Outcome, OutcomeModelResult], OneForEach(Outcome)]
    policies: ByPolicy[PolicyResult]
    best_simple_baseline: PolicyName
    versus_always_cod: Comparison
    versus_best_simple: Comparison
    with_hindsight: UpperBound
    with_true_probabilities: UpperBound
    sensitivity: Annotated[dict[Assumption, list[Scenario]], OneForEach(Assumption)]


def evaluate(
    models: OutcomeModels,
    averages: OutcomeProbabilities[Column],
    test: Dataset,
    config: PolicyConfig,
    thresholds: Thresholds,
) -> Evaluation:
    predicted = models.predict(test.observable)
    chosen = choose_actions(predicted, averages, test.order_values, config, thresholds.otp)
    realized = test.realized_outcomes.contributions(test.order_values, config.merchant_economics)
    expected = test.true_probabilities.contributions(test.order_values, config.merchant_economics)
    cod_delivered = test.oracle[Outcome.COD_RTO].to_numpy() == 0
    policies = {
        name: _policy_result(actions, realized, cod_delivered) for name, actions in chosen.items()
    }
    best_simple = max(SIMPLE_BASELINES, key=lambda name: policies[name].contribution_per_order)

    def compare(baseline: PolicyName, seed: int) -> Comparison:
        wrysk = of_chosen(chosen[PolicyName.WRYSK], realized)
        difference = wrysk - of_chosen(chosen[baseline], realized)
        return Comparison(
            baseline=baseline,
            improvement_per_order=difference.mean(),
            interval_95=interval_95(difference, test.observable["customer_id"], seed),
        )

    def bound(values: dict[Action, Column]) -> UpperBound:
        best = best_actions(values, config.tie_break_order)
        reached = of_chosen(chosen[PolicyName.WRYSK], values)
        possible = of_chosen(best, values)
        return UpperBound(
            contribution_per_order=possible.mean(),
            wrysk_contribution_per_order=reached.mean(),
            regret_per_order=(possible - reached).mean(),
            actions=distribution(best),
        )

    return Evaluation(
        scope="temporally held-out synthetic simulator",
        versions=Versions(),
        config_version=config.config_version,
        test_orders=len(test.observable),
        risk_model=_risk_model_result(predicted, test, thresholds.risky),
        outcome_models=_outcome_model_results(models, test),
        policies=policies,
        best_simple_baseline=best_simple,
        versus_always_cod=compare(PolicyName.ALWAYS_COD, seed=42),
        versus_best_simple=compare(best_simple, seed=43),
        with_hindsight=bound(realized),
        with_true_probabilities=bound(expected),
        sensitivity=sensitivity(predicted, test.order_values, config),
    )


def _risk_model_result(
    predicted: OutcomeProbabilities[Column], test: Dataset, threshold: float
) -> RiskModelResult:
    returned = test.oracle[Outcome.COD_RTO].to_numpy()
    flagged = predicted.cod_rto >= threshold
    return RiskModelResult(
        threshold=threshold,
        precision=precision_score(returned, flagged),
        recall=recall_score(returned, flagged),
        f1=f1_score(returned, flagged),
        false_positives=int((flagged & (returned == 0)).sum()),
        reliability=reliability(returned, predicted.cod_rto),
    )


def _outcome_model_results(
    models: OutcomeModels, test: Dataset
) -> dict[Outcome, OutcomeModelResult]:
    results: dict[Outcome, OutcomeModelResult] = {}
    for outcome in Outcome:
        orders, labels = examples(test, outcome)
        results[outcome] = OutcomeModelResult(
            orders=len(orders),
            prevalence=labels.mean(),
            scores=score(labels, models.by_outcome[outcome].predict(orders)),
        )
    return results


def _policy_result(
    actions: Actions, realized: dict[Action, Column], cod_delivered: NDArray[np.bool_]
) -> PolicyResult:
    values = of_chosen(actions, realized)
    intervened = actions != Action.COD
    needless = intervened & cod_delivered
    cost = np.maximum(realized[Action.COD] - values, 0.0)[needless]
    return PolicyResult(
        contribution_per_order=values.mean(),
        total_contribution=values.sum(),
        actions=distribution(actions),
        intervention_rate=intervened.mean(),
        needless_interventions=int(needless.sum()),
        needless_intervention_cost=cost.sum(),
    )
