"""Tests for address resolver behavior."""

import pytest

from finn_bydel.address_resolver import MockAddressResolver
from finn_bydel.exceptions import AddressNotFoundError, MissingAddressFieldError
from finn_bydel.models import Address


def test_mock_resolver_returns_coordinate_for_known_address() -> None:
    resolver = MockAddressResolver()

    coordinate = resolver.resolve(
        Address(
            street_name="Grenseveien",
            house_number="95",
            postal_code="0663",
            municipality_number="0301",
        )
    )

    assert coordinate.latitude == pytest.approx(59.9143)
    assert coordinate.longitude == pytest.approx(10.7905)


def test_mock_resolver_rejects_missing_fields() -> None:
    resolver = MockAddressResolver()

    with pytest.raises(MissingAddressFieldError):
        resolver.resolve(
            Address(
                street_name="",
                house_number="95",
                postal_code="0663",
                municipality_number="0301",
            )
        )


def test_mock_resolver_raises_when_address_is_unknown() -> None:
    resolver = MockAddressResolver()

    with pytest.raises(AddressNotFoundError):
        resolver.resolve(
            Address(
                street_name="Unknown",
                house_number="1",
                postal_code="0000",
                municipality_number="0301",
            )
        )
