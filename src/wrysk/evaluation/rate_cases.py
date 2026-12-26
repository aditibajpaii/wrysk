import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from wrysk.data.dataset import Split, build_dataset
from wrysk.data.world import OutcomeRates
from wrysk.domain.choices import of_chosen
from wrysk.domain.policy import PolicyConfig
from wrysk.evaluation.freeze import choose_thresholds
from wrysk.evaluation.policies import (
    SIMPLE_BASELINES,
    ByPolicy,
    PolicyName,
    average_rates,
    choose_actions,
)
from wrysk.learning.training import train
from wrysk.schema import Frozen
from wrysk.versions import Versions

SEEDS = range(2026, 2031)
BEST_POSSIBLE = "best_possible"
RATE_CASES = {
    "published": OutcomeRates(),
    "version_2": OutcomeRates(0.343, 0.792, 0.476, 0.717, 0.158),
    "cod_rto_22.3": OutcomeRates(cod_rto=0.223),
    "cod_rto_37.5": OutcomeRates(cod_rto=0.375),
    "otp_completion_79": OutcomeRates(otp_completion=0.79),
    "otp_completion_98": OutcomeRates(otp_completion=0.98),
    "otp_rto_reduction_20": OutcomeRates(otp_rto_reduction=0.20),
    "otp_rto_reduction_40": OutcomeRates(otp_rto_reduction=0.40),
    "prepaid_conversion_50": OutcomeRates(prepaid_conversion=0.50),
    "prepaid_conversion_80": OutcomeRates(prepaid_conversion=0.80),
    "prepaid_failure_3.6": OutcomeRates(prepaid_failure=0.036),
    "prepaid_failure_9": OutcomeRates(prepaid_failure=0.09),
}


class RateCase(Frozen):
    rates: OutcomeRates
    contribution_per_order: ByPolicy[float]
    best_possible_per_order: float
    best_simple_baseline: PolicyName
    improvement_per_order: float
    improvement_by_seed: dict[int, float]

    @property
    def worlds_ahead(self) -> int:
        return sum(improvement > 0 for improvement in self.improvement_by_seed.values())


class RateCaseReport(Frozen):
    scope: str
    versions: Versions
    config_version: str
    cases: dict[str, RateCase]


def evaluate_rate_cases(config: PolicyConfig) -> RateCaseReport:
    values = Parallel(n_jobs=-2)(
        delayed(_expected_per_order)(rates, seed, config)
        for rates in RATE_CASES.values()
        for seed in SEEDS
    )
    worlds = pd.DataFrame(values, index=pd.MultiIndex.from_product([RATE_CASES, SEEDS]))
    return RateCaseReport(
        scope="synthetic simulator, test split, true probabilities",
        versions=Versions(),
        config_version=config.config_version,
        cases={name: _rate_case(rates, worlds.loc[name]) for name, rates in RATE_CASES.items()},
    )


def _expected_per_order(rates: OutcomeRates, seed: int, config: PolicyConfig) -> dict[str, float]:
    dataset = build_dataset(seed, rates=rates)
    models, _ = train(dataset, seed=2026)
    thresholds = choose_thresholds(
        models, dataset.only(Split.VALIDATION), config.merchant_economics
    )
    test = dataset.only(Split.TEST)
    expected = test.true_probabilities.contributions(test.order_values, config.merchant_economics)
    predicted = models.predict(test.observable)
    averages = average_rates(dataset.only(Split.TRAIN), len(test.observable))
    chosen = choose_actions(predicted, averages, test.order_values, config, thresholds.otp)
    best_possible = np.max(list(expected.values()), axis=0)
    return {
        **{name.value: of_chosen(actions, expected).mean() for name, actions in chosen.items()},
        BEST_POSSIBLE: best_possible.mean(),
    }


def _rate_case(rates: OutcomeRates, by_seed: pd.DataFrame) -> RateCase:
    means = by_seed.mean()
    best_simple = max(SIMPLE_BASELINES, key=lambda name: means[name])
    improvement = by_seed[PolicyName.WRYSK] - by_seed[best_simple]
    return RateCase(
        rates=rates,
        contribution_per_order={name: means[name] for name in PolicyName},
        best_possible_per_order=means[BEST_POSSIBLE],
        best_simple_baseline=best_simple,
        improvement_per_order=improvement.mean(),
        improvement_by_seed=improvement.to_dict(),
    )
