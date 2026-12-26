import httpx2

from wrysk.agent.ports import Services
from wrysk.integrations.google_maps import GoogleMaps
from wrysk.integrations.razorpay import Razorpay
from wrysk.integrations.simulated import SimulatedMap, SimulatedMessenger, SimulatedPaymentLinks
from wrysk.integrations.twilio import TwilioWhatsApp
from wrysk.settings import (
    GoogleMapsCredentials,
    RazorpayCredentials,
    Settings,
    TwilioCredentials,
)


def connect_services(settings: Settings, http: httpx2.Client) -> Services:
    return Services(
        geocoder=GoogleMaps(GoogleMapsCredentials(), http)
        if settings.live_geocode
        else SimulatedMap(),
        messenger=TwilioWhatsApp(TwilioCredentials(), http)
        if settings.live_whatsapp
        else SimulatedMessenger(),
        payment_links=Razorpay(RazorpayCredentials(), http)
        if settings.live_razorpay
        else SimulatedPaymentLinks(),
    )
