import math

from wrysk.domain.decisions import PricedDecision
from wrysk.domain.economics import Action, MerchantEconomics, discount_ceiling
from wrysk.domain.orders import Order
from wrysk.schema import Frozen

RATE_STEPS = 10_000
ASK_AGAIN = "Maaf kijiye, samajh nahi aaya. Online payment ke liye YES, warna NO reply karein."


class Offer(Frozen):
    discount_rate: float
    full_price_paise: int
    price_paise: int


def best_offer(order: Order, decision: PricedDecision, merchant: MerchantEconomics) -> Offer | None:
    ceiling = discount_ceiling(
        order.order_value,
        decision.probabilities.odds(Action.PREPAID),
        decision.expected_contributions[decision.action],
        merchant,
    )
    rate = math.floor(ceiling * RATE_STEPS) / RATE_STEPS
    if rate <= 0.0:
        return None
    return Offer(
        discount_rate=rate,
        full_price_paise=round(order.order_value * 100),
        price_paise=round(order.order_value * (1.0 - rate) * 100),
    )


def offer_message(order_id: str, offer: Offer) -> str:
    saving = offer.full_price_paise - offer.price_paise
    return (
        f"Namaste! Aapka order {order_id} {_rupees(offer.full_price_paise)} ka hai. "
        f"Abhi online pay karein toh {_rupees(offer.price_paise)} lagenge, "
        f"yaani {_rupees(saving)} ki bachat. "
        "Payment link bhejein? YES ya NO reply karein."
    )


def _rupees(paise: int) -> str:
    return f"₹{paise / 100:,.2f}"
