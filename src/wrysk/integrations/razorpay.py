from dataclasses import dataclass
from typing import override

import httpx2
from pydantic import BaseModel

from wrysk.agent.ports import PaymentLink, PaymentLinks
from wrysk.settings import RazorpayCredentials

PAYMENT_LINKS_URL = "https://api.razorpay.com/v1/payment_links"


class CreatedLink(BaseModel):
    id: str
    short_url: str


@dataclass(frozen=True, slots=True)
class Razorpay(PaymentLinks):
    credentials: RazorpayCredentials
    http: httpx2.Client

    @override
    def create(self, order_id: str, amount_paise: int, phone: str) -> PaymentLink:
        response = self.http.post(
            PAYMENT_LINKS_URL,
            json={
                "amount": amount_paise,
                "currency": "INR",
                "description": f"Payment for order {order_id}",
                "reference_id": order_id,
                "customer": {"contact": phone},
            },
            auth=(
                self.credentials.razorpay_key_id,
                self.credentials.razorpay_key_secret.get_secret_value(),
            ),
        )
        response.raise_for_status()
        created = CreatedLink.model_validate_json(response.content)
        return PaymentLink(link_id=created.id, url=created.short_url)
