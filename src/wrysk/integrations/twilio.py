from dataclasses import dataclass
from typing import override

import httpx2

from wrysk.agent.ports import Messenger
from wrysk.settings import TwilioCredentials


@dataclass(frozen=True, slots=True)
class TwilioWhatsApp(Messenger):
    credentials: TwilioCredentials
    http: httpx2.Client

    @override
    def send(self, phone: str, text: str) -> None:
        account = self.credentials.twilio_account_sid
        response = self.http.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{account}/Messages.json",
            data={
                "From": self.credentials.twilio_whatsapp_from,
                "To": f"whatsapp:{phone}",
                "Body": text,
            },
            auth=(account, self.credentials.twilio_auth_token.get_secret_value()),
        )
        response.raise_for_status()
