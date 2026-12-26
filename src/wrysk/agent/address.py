import re

from wrysk.agent.contract import AddressChecked, AddressProblem
from wrysk.agent.ports import Geocoder
from wrysk.agent.readers import AddressParts

PINCODE = re.compile(r"[1-9]\d{5}")


def check_parts(parts: AddressParts, written: str, geocoder: Geocoder) -> AddressChecked:
    problems = _missing_parts(parts, written)
    if not problems and not _is_on_map(parts, geocoder):
        problems = [AddressProblem.NOT_ON_MAP]
    return AddressChecked(verified=not problems, problems=tuple(problems))


def _missing_parts(parts: AddressParts, written: str) -> list[AddressProblem]:
    text = _letters_and_digits(written)
    pincode = _letters_and_digits(parts.pincode or "")
    has_pincode = PINCODE.fullmatch(pincode) is not None and pincode in text
    beside_pincode = text.replace(pincode, " ") if has_pincode else text
    house = _letters_and_digits(parts.house or "")
    area = _letters_and_digits(parts.area or "")
    city = _letters_and_digits(parts.city or "")
    found = {
        AddressProblem.NO_HOUSE_NUMBER: re.search(r"\d", house) and house in beside_pincode,
        AddressProblem.NO_AREA: area and area in beside_pincode,
        AddressProblem.NO_CITY: city and city in beside_pincode,
        AddressProblem.NO_PINCODE: has_pincode,
    }
    return [problem for problem, is_found in found.items() if not is_found]


def _is_on_map(parts: AddressParts, geocoder: Geocoder) -> bool:
    query = f"{parts.house}, {parts.area}, {parts.city} {parts.pincode}"
    return geocoder.pincode_of(query) == _letters_and_digits(parts.pincode or "")


def _letters_and_digits(text: str) -> str:
    return "".join(character for character in text.casefold() if character.isalnum())
