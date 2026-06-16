"""Tests for high-level borough service orchestration."""

from datetime import UTC, datetime
from pathlib import Path

from finn_bydel import Address, BoroughLookupService, BoroughService, MockAddressResolver


SAMPLE_GEOJSON = Path(__file__).resolve().parents[1] / "finn_bydel" / "data" / "sample_boroughs.geojson"


def test_service_returns_expected_lookup_result() -> None:
    service = BoroughService(
        address_resolver=MockAddressResolver(),
        borough_lookup_service=BoroughLookupService(SAMPLE_GEOJSON),
        clock=lambda: datetime(2026, 6, 15, 12, 0, 0, tzinfo=UTC),
    )

    result = service.find_borough(
        Address(
            street_name="Grenseveien",
            house_number="95",
            postal_code="0663",
            municipality_number="0301",
        )
    )

    assert result.to_dict() == {
        "borough_code": "02",
        "borough_name": "Gamle Oslo",
        "source": "GeoJSON borough boundaries",
        "calculated_at": "2026-06-15T12:00:00Z",
    }
