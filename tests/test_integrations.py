import json
from collections.abc import Callable
from pathlib import Path
from urllib.parse import parse_qs

import httpx2
import pytest
from pydantic import ValidationError

from wrysk.agent.ports import PaymentLink, Services
from wrysk.integrations.connect import connect_services
from wrysk.integrations.google_maps import GoogleMaps
from wrysk.integrations.simulated import SimulatedMap
from wrysk.settings import Settings

KEYS = {
    "GOOGLE_MAPS_API_KEY": "map-key",
    "TWILIO_ACCOUNT_SID": "AC1",
    "TWILIO_AUTH_TOKEN": "twilio-token",
    "TWILIO_WHATSAPP_FROM": "whatsapp:+14155238886",
    "RAZORPAY_KEY_ID": "rzp_test_1",
    "RAZORPAY_KEY_SECRET": "razorpay-secret",
}
EVERYTHING_LIVE = {"LIVE_GEOCODE": "true", "LIVE_WHATSAPP": "true", "LIVE_RAZORPAY": "true"}

type Answer = Callable[[httpx2.Request], httpx2.Response]


@pytest.fixture(autouse=True)
def empty_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    for name in (*KEYS, *EVERYTHING_LIVE):
        monkeypatch.delenv(name, raising=False)


def live_services(monkeypatch: pytest.MonkeyPatch, answer: Answer) -> Services:
    for name, value in {**KEYS, **EVERYTHING_LIVE}.items():
        monkeypatch.setenv(name, value)
    return connect_services(Settings(), httpx2.Client(transport=httpx2.MockTransport(answer)))


def test_razorpay_is_asked_for_the_exact_amount(monkeypatch: pytest.MonkeyPatch) -> None:
    def answer(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        assert request.url == "https://api.razorpay.com/v1/payment_links"
        assert request.headers["authorization"].startswith("Basic ")
        assert (body["amount"], body["currency"]) == (98_000, "INR")
        assert body["customer"] == {"contact": "+919876543210"}
        assert body["reference_id"] == "ORDER-1"
        return httpx2.Response(200, json={"id": "plink_1", "short_url": "https://rzp.io/i/1"})

    link = live_services(monkeypatch, answer).payment_links.create(
        "ORDER-1", 98_000, "+919876543210"
    )

    assert link == PaymentLink("plink_1", "https://rzp.io/i/1")


def test_twilio_messages_the_buyer(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[dict[str, list[str]]] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        assert request.url == "https://api.twilio.com/2010-04-01/Accounts/AC1/Messages.json"
        sent.append(parse_qs(request.content.decode()))
        return httpx2.Response(201, json={"sid": "SM1"})

    live_services(monkeypatch, answer).messenger.send("+919876543210", "Namaste!")

    assert sent == [
        {
            "From": ["whatsapp:+14155238886"],
            "To": ["whatsapp:+919876543210"],
            "Body": ["Namaste!"],
        }
    ]


def test_a_rejected_message_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    services = live_services(monkeypatch, lambda _: httpx2.Response(400))

    with pytest.raises(httpx2.HTTPStatusError):
        services.messenger.send("+919876543210", "Namaste!")


@pytest.mark.parametrize(
    ("answer", "pincode"),
    [
        (
            {
                "status": "OK",
                "results": [
                    {"address_components": [{"long_name": "110005", "types": ["postal_code"]}]}
                ],
            },
            "110005",
        ),
        (
            {
                "status": "OK",
                "results": [
                    {
                        "partial_match": True,
                        "address_components": [{"long_name": "110005", "types": ["postal_code"]}],
                    }
                ],
            },
            None,
        ),
        (
            {
                "status": "OK",
                "results": [
                    {"address_components": [{"long_name": "Delhi", "types": ["locality"]}]}
                ],
            },
            None,
        ),
        ({"status": "ZERO_RESULTS", "results": []}, None),
    ],
    ids=["exact", "guessed", "no postal code", "unknown place"],
)
def test_google_gives_a_pincode_only_for_an_exact_match(
    monkeypatch: pytest.MonkeyPatch, answer: dict, pincode: str | None
) -> None:
    services = live_services(monkeypatch, lambda _: httpx2.Response(200, json=answer))

    assert services.geocoder.pincode_of("Flat 12, Karol Bagh, New Delhi 110005") == pincode


def test_a_refused_google_key_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    refused = httpx2.Response(200, json={"status": "REQUEST_DENIED", "results": []})
    services = live_services(monkeypatch, lambda _: refused)

    with pytest.raises(ValidationError, match="status"):
        services.geocoder.pincode_of("Flat 12, Karol Bagh, New Delhi 110005")


def test_each_service_goes_live_on_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "map-key")

    with httpx2.Client() as http:
        assert isinstance(connect_services(Settings(), http).geocoder, SimulatedMap)
        monkeypatch.setenv("LIVE_GEOCODE", "true")
        assert isinstance(connect_services(Settings(), http).geocoder, GoogleMaps)


def test_a_live_service_without_its_key_stops_the_start(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIVE_RAZORPAY", "true")

    with httpx2.Client() as http, pytest.raises(ValidationError, match="razorpay_key_id"):
        connect_services(Settings(), http)
