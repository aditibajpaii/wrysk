from dataclasses import dataclass
from typing import NamedTuple, Protocol


class PaymentLink(NamedTuple):
    link_id: str
    url: str


class Geocoder(Protocol):
    def pincode_of(self, address: str) -> str | None: ...


class Messenger(Protocol):
    def send(self, phone: str, text: str) -> None: ...


class PaymentLinks(Protocol):
    def create(self, order_id: str, amount_paise: int, phone: str) -> PaymentLink: ...


@dataclass(frozen=True, slots=True)
class Services:
    geocoder: Geocoder
    messenger: Messenger
    payment_links: PaymentLinks
