from fastapi import APIRouter

from wrysk.api.backend import BackendDep
from wrysk.evaluation.held_out import Evaluation
from wrysk.evaluation.rate_cases import RateCaseReport
from wrysk.learning.leakage import LeakageReport
from wrysk.schema import Frozen

router = APIRouter(prefix="/evidence", tags=["evidence"])


class Evidence(Frozen):
    evaluation: Evaluation
    leakage: LeakageReport
    rate_cases: RateCaseReport


@router.get("")
def get_evidence(backend: BackendDep) -> Evidence:
    return Evidence(
        evaluation=backend.evaluation, leakage=backend.leakage, rate_cases=backend.rate_cases
    )
