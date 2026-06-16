"""Tests for Kartverket resolver response handling."""

import json
from urllib.parse import parse_qs, urlparse

import pytest

from finn_bydel.address_resolver import KartverketAddressResolver
from finn_bydel.exceptions import AddressNotFoundError
from finn_bydel.models import Address


class FakeResponse:
    """Small context manager matching urllib response behavior used by the resolver."""

    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = payload

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


def test_kartverket_resolver_suggests_official_postal_code(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_urlopen(url: str, timeout: float) -> FakeResponse:
        query = parse_qs(urlparse(url).query)
        if "postnummer" in query:
            return FakeResponse({"adresser": []})
        return FakeResponse(
            {
                "adresser": [
                    {
                        "adressenavn": "Hekkveien",
                        "nummer": 18,
                        "postnummer": "0571",
                    }
                ]
            }
        )

    monkeypatch.setattr("finn_bydel.address_resolver.urlopen", fake_urlopen)
    resolver = KartverketAddressResolver()

    with pytest.raises(AddressNotFoundError, match="Did you mean postal code 0571"):
        resolver.resolve(
            Address(
                street_name="Hekkveien",
                house_number="18",
                postal_code="0751",
                municipality_number="0301",
            )
        )
