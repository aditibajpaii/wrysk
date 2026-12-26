from typing import Annotated

from pydantic import ConfigDict, Field

from wrysk.domain.economics import Rate
from wrysk.schema import Frozen

Text = Annotated[str, Field(min_length=1)]
Count = Annotated[int, Field(ge=0)]
Positive = Annotated[float, Field(gt=0)]


class PlacedOrder(Frozen):
    model_config = ConfigDict(allow_inf_nan=False, str_strip_whitespace=True)

    order_id: Text
    category: Text
    pincode: Text
    order_value: Positive
    order_hour: Annotated[int, Field(ge=0, le=23)]
    day_of_week: Annotated[int, Field(ge=0, le=6)]
    month: Annotated[int, Field(ge=1, le=12)]
    is_weekend: bool
    festival_period: bool
    phone_verified: bool
    address_quality_signal: Rate


class Order(PlacedOrder):
    customer_prior_orders: Count
    customer_prior_rto_rate: Rate
    customer_prior_delivery_rate: Rate
    customer_prior_prepaid_attempts: Count
    customer_prior_prepaid_success_rate: Rate
    customer_order_value_ratio: Positive
    pincode_prior_orders: Count
    pincode_prior_rto_rate: Rate


CATEGORICAL_FEATURES = ("category", "pincode")
NUMERIC_FEATURES = tuple(
    name for name in Order.model_fields if name not in {"order_id", *CATEGORICAL_FEATURES}
)
FEATURES = (*CATEGORICAL_FEATURES, *NUMERIC_FEATURES)
HISTORY_FEATURES = tuple(
    name for name in Order.model_fields if name not in PlacedOrder.model_fields
)
