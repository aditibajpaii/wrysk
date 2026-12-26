import re
from typing import override

from wrysk.agent.ports import Geocoder, Messenger, PaymentLink, PaymentLinks


class SimulatedMap(Geocoder):
    @override
    def pincode_of(self, address: str) -> str | None:
        found = re.search(r"\d{6}", address.replace(" ", ""))
        return found.group() if found else None


class SimulatedMessenger(Messenger):
    @override
    def send(self, phone: str, text: str) -> None:
        pass


class SimulatedPaymentLinks(PaymentLinks):
    @override
    def create(self, order_id: str, amount_paise: int, phone: str) -> PaymentLink:
        return PaymentLink(
            link_id=f"simulated-{order_id}", url=f"https://example.com/simulated-payment/{order_id}"
        )
