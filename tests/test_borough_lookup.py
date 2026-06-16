"""Tests for GeoJSON borough lookup."""

import pytest
from pathlib import Path

from finn_bydel.borough_lookup import BoroughLookupService
from finn_bydel.exceptions import BoroughNotFoundError, InvalidGeoJSONError
from finn_bydel.models import AddressCoordinate


SAMPLE_GEOJSON = Path(__file__).resolve().parents[1] / "finn_bydel" / "data" / "sample_boroughs.geojson"
INVALID_MISSING_PROPERTIES_GEOJSON = Path(__file__).resolve().parent / "data" / "invalid_missing_properties.geojson"


def test_lookup_returns_gamle_oslo_for_point_inside_boundary() -> None:
    service = BoroughLookupService(SAMPLE_GEOJSON)

    borough = service.find_borough(
        AddressCoordinate(latitude=59.9143, longitude=10.7905, source="test")
    )

    assert borough.borough_code == "02"
    assert borough.borough_name == "Gamle Oslo"


def test_lookup_raises_when_point_is_outside_boundaries() -> None:
    service = BoroughLookupService(SAMPLE_GEOJSON)

    with pytest.raises(BoroughNotFoundError):
        service.find_borough(
            AddressCoordinate(latitude=60.0, longitude=11.0, source="test")
        )


def test_lookup_raises_for_missing_geojson() -> None:
    with pytest.raises(InvalidGeoJSONError):
        BoroughLookupService("does-not-exist.geojson")


def test_lookup_raises_for_geojson_missing_required_properties() -> None:
    with pytest.raises(InvalidGeoJSONError):
        BoroughLookupService(INVALID_MISSING_PROPERTIES_GEOJSON)
