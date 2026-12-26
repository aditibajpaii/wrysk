from dataclasses import dataclass
from typing import Literal, override

import httpx2
from pydantic import BaseModel

from wrysk.agent.ports import Geocoder
from wrysk.settings import GoogleMapsCredentials

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"


class Component(BaseModel):
    long_name: str
    types: list[str]


class Match(BaseModel):
    address_components: list[Component]
    partial_match: bool = False


class GeocodeAnswer(BaseModel):
    status: Literal["OK", "ZERO_RESULTS"]
    results: list[Match]


@dataclass(frozen=True, slots=True)
class GoogleMaps(Geocoder):
    credentials: GoogleMapsCredentials
    http: httpx2.Client

    @override
    def pincode_of(self, address: str) -> str | None:
        key = self.credentials.google_maps_api_key.get_secret_value()
        response = self.http.get(
            GEOCODE_URL, params={"address": address, "region": "in", "key": key}
        )
        response.raise_for_status()
        answer = GeocodeAnswer.model_validate_json(response.content)
        exact = [match for match in answer.results if not match.partial_match]
        pincodes = [
            component.long_name
            for match in exact[:1]
            for component in match.address_components
            if "postal_code" in component.types
        ]
        return pincodes[0] if pincodes else None
