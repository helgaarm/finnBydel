"""Address coordinate resolver implementations."""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from finn_bydel.exceptions import AddressNotFoundError, MissingAddressFieldError
from finn_bydel.models import Address, AddressCoordinate

logger = logging.getLogger(__name__)


class AddressResolver(ABC):
    """Interface for resolving an address to a WGS84 coordinate."""

    @abstractmethod
    def resolve(self, address: Address) -> AddressCoordinate:
        """Resolve an address to coordinates."""


class MockAddressResolver(AddressResolver):
    """Deterministic resolver for tests and local development."""

    def __init__(self, coordinates: dict[tuple[str, str, str, str], AddressCoordinate] | None = None) -> None:
        self._coordinates = coordinates or {
            ("grenseveien", "95", "0663", "0301"): AddressCoordinate(
                latitude=59.9143,
                longitude=10.7905,
                source="Mock address resolver",
            )
        }

    def resolve(self, address: Address) -> AddressCoordinate:
        """Return configured mock coordinates for an address."""

        _validate_address(address)
        key = _address_key(address)
        logger.info("Resolving address with mock resolver", extra={"address_key": key})

        coordinate = self._coordinates.get(key)
        if coordinate is None:
            raise AddressNotFoundError(f"Address was not found by mock resolver: {address}")
        return coordinate


class KartverketAddressResolver(AddressResolver):
    """Resolve coordinates using Kartverket's public Adresse API.

    The implementation is isolated behind the same interface as the mock
    resolver, so a later Matrikkel or internal integration can replace it
    without changing borough lookup code.
    """

    def __init__(self, base_url: str = "https://ws.geonorge.no/adresser/v1/sok", timeout_seconds: float = 10.0) -> None:
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds

    def resolve(self, address: Address) -> AddressCoordinate:
        """Resolve an address using Kartverket Adresse API."""

        _validate_address(address)
        url = self._build_url(address, include_postal_code=True, hits_per_page=1)
        logger.info("Resolving address with Kartverket Adresse API", extra={"url": url})

        payload = self._fetch_payload(url, address)

        addresses = payload.get("adresser") or []
        if not addresses:
            suggestion = self._find_postal_code_suggestion(address)
            if suggestion:
                raise AddressNotFoundError(
                    f"Address was not found by Kartverket Adresse API with postal code {address.postal_code}. "
                    f"Did you mean postal code {suggestion}?"
                )
            raise AddressNotFoundError(f"Address was not found by Kartverket Adresse API: {address}")

        representasjonspunkt = addresses[0].get("representasjonspunkt") or {}
        latitude = representasjonspunkt.get("lat")
        longitude = representasjonspunkt.get("lon")
        if latitude is None or longitude is None:
            raise AddressNotFoundError(f"Kartverket response did not contain coordinates for: {address}")

        return AddressCoordinate(
            latitude=float(latitude),
            longitude=float(longitude),
            source="Kartverket Adresse API",
        )

    def _build_url(self, address: Address, include_postal_code: bool, hits_per_page: int) -> str:
        params = {
            "sok": f"{address.street_name} {address.house_number}",
            "kommunenummer": address.municipality_number,
            "treffPerSide": str(hits_per_page),
        }
        if include_postal_code:
            params["postnummer"] = address.postal_code
        return f"{self.base_url}?{urlencode(params)}"

    def _fetch_payload(self, url: str, address: Address) -> dict[str, object]:
        try:
            with urlopen(url, timeout=self.timeout_seconds) as response:
                return json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise AddressNotFoundError(f"Could not resolve address using Kartverket Adresse API: {address}") from exc

    def _find_postal_code_suggestion(self, address: Address) -> str | None:
        suggestion_url = self._build_url(address, include_postal_code=False, hits_per_page=10)
        logger.info("Looking for Kartverket address suggestions", extra={"url": suggestion_url})
        payload = self._fetch_payload(suggestion_url, address)
        for candidate in payload.get("adresser") or []:
            if not isinstance(candidate, dict):
                continue
            if (
                str(candidate.get("adressenavn", "")).casefold() == address.street_name.strip().casefold()
                and str(candidate.get("nummer", "")) == address.house_number.strip()
            ):
                postal_code = candidate.get("postnummer")
                return str(postal_code) if postal_code else None
        return None


def _address_key(address: Address) -> tuple[str, str, str, str]:
    return (
        address.street_name.strip().casefold(),
        address.house_number.strip(),
        address.postal_code.strip(),
        address.municipality_number.strip(),
    )


def _validate_address(address: Address) -> None:
    missing_fields = [
        field_name
        for field_name, value in (
            ("street_name", address.street_name),
            ("house_number", address.house_number),
            ("postal_code", address.postal_code),
            ("municipality_number", address.municipality_number),
        )
        if not str(value).strip()
    ]
    if missing_fields:
        raise MissingAddressFieldError(f"Missing required address field(s): {', '.join(missing_fields)}")
