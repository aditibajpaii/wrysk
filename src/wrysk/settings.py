from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

FROM_ENVIRONMENT = SettingsConfigDict(
    env_file=".env", env_ignore_empty=True, extra="ignore", frozen=True
)


class Settings(BaseSettings):
    model_config = FROM_ENVIRONMENT

    anthropic_api_key: SecretStr | None = None
    live_geocode: bool = False
    live_whatsapp: bool = False
    live_razorpay: bool = False


class GoogleMapsCredentials(BaseSettings):
    model_config = FROM_ENVIRONMENT

    google_maps_api_key: SecretStr


class TwilioCredentials(BaseSettings):
    model_config = FROM_ENVIRONMENT

    twilio_account_sid: str
    twilio_auth_token: SecretStr
    twilio_whatsapp_from: str


class RazorpayCredentials(BaseSettings):
    model_config = FROM_ENVIRONMENT

    razorpay_key_id: str
    razorpay_key_secret: SecretStr
