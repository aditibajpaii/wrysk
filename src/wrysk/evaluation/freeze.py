import numpy as np
from sklearn.metrics import f1_score

from wrysk.data.dataset import Dataset
from wrysk.domain.choices import of_chosen
from wrysk.domain.economics import MerchantEconomics
from wrysk.evaluation.policies import otp_above
from wrysk.learning.models import OutcomeModels
from wrysk.schema import Frozen

CUTOFFS = np.linspace(0.05, 0.95, 37)


class Thresholds(Frozen):
    risky: float
    otp: float
    validation_f1: float
    validation_contribution_per_order: float


def choose_thresholds(
    models: OutcomeModels, validation: Dataset, merchant: MerchantEconomics
) -> Thresholds:
    cod_rto = models.predict(validation.observable).cod_rto
    outcomes = validation.realized_outcomes
    realized = outcomes.contributions(validation.order_values, merchant)
    f1 = np.array([f1_score(outcomes.cod_rto, cod_rto >= cutoff) for cutoff in CUTOFFS])
    contribution = np.array(
        [of_chosen(otp_above(cutoff, cod_rto), realized).mean() for cutoff in CUTOFFS]
    )
    return Thresholds(
        risky=CUTOFFS[f1.argmax()],
        otp=CUTOFFS[contribution.argmax()],
        validation_f1=f1.max(),
        validation_contribution_per_order=contribution.max(),
    )
