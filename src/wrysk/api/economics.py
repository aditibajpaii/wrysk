import numpy as np
from fastapi import APIRouter

from wrysk.api.backend import BackendDep
from wrysk.domain.economics import MerchantEconomics, break_even_rto, smallest_profitable_order
from wrysk.schema import Frozen

ORDER_VALUES = np.arange(200.0, 10_001.0, 100.0)

router = APIRouter(prefix="/economics", tags=["economics"])


class BreakEvenPoint(Frozen):
    order_value: float
    cod_rto: float


class BreakEvenCurve(Frozen):
    points: list[BreakEvenPoint]
    smallest_profitable_order: float | None


@router.get("")
def get_economics(backend: BackendDep) -> MerchantEconomics:
    return backend.engine.config.merchant_economics


@router.post("/break-even")
def get_break_even_curve(merchant: MerchantEconomics) -> BreakEvenCurve:
    rates = break_even_rto(ORDER_VALUES, merchant).tolist()
    return BreakEvenCurve(
        points=[
            BreakEvenPoint(order_value=value, cod_rto=rate)
            for value, rate in zip(ORDER_VALUES.tolist(), rates, strict=True)
        ],
        smallest_profitable_order=smallest_profitable_order(merchant),
    )
