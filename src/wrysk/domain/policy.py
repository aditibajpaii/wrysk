from typing import Annotated, Self

from pydantic import AfterValidator, ConfigDict

from wrysk.domain.economics import Action, MerchantEconomics
from wrysk.domain.orders import Text
from wrysk.schema import Frozen


def _each_action_once(actions: tuple[Action, ...]) -> tuple[Action, ...]:
    if sorted(actions) != sorted(Action):
        raise ValueError("must list every action exactly once")
    return actions


class PolicyConfig(Frozen):
    model_config = ConfigDict(extra="forbid")

    config_version: Text
    merchant_economics: MerchantEconomics
    tie_break_order: Annotated[tuple[Action, ...], AfterValidator(_each_action_once)]

    def with_economics(self, **changes: float) -> Self:
        merchant = MerchantEconomics(**{**self.merchant_economics.model_dump(), **changes})
        return self.model_copy(update={"merchant_economics": merchant})
