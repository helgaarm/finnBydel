"""Runtime configuration helpers."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TypedDict

from finn_bydel.address_resolver import AddressResolver, KartverketAddressResolver, MockAddressResolver
from finn_bydel.borough_lookup import BoroughLookupService
from finn_bydel.borough_service import BoroughService

DEFAULT_GEOJSON_PATH = Path(__file__).resolve().parent / "data" / "sample_boroughs.geojson"
DEFAULT_REAL_GEOJSON_PATH = Path(__file__).resolve().parent / "data" / "oslo_boroughs_osm.geojson"


class RuntimeConfig(TypedDict):
    """Runtime source configuration shown by the API."""

    address_source: str
    geojson_path: str
    boundary_source_name: str


def create_address_resolver_from_env() -> AddressResolver:
    """Create an address resolver from FINN_BYDEL_ADDRESS_SOURCE."""

    source = os.getenv("FINN_BYDEL_ADDRESS_SOURCE", "mock").strip().casefold()
    if source == "mock":
        return MockAddressResolver()
    if source == "kartverket":
        return KartverketAddressResolver()
    raise ValueError("FINN_BYDEL_ADDRESS_SOURCE must be either 'mock' or 'kartverket'")


def create_borough_service_from_env() -> BoroughService:
    """Create a BoroughService from environment variables.

    Environment variables:
    - FINN_BYDEL_ADDRESS_SOURCE: mock or kartverket
    - FINN_BYDEL_GEOJSON_PATH: path to borough boundary GeoJSON
    - FINN_BYDEL_BOUNDARY_SOURCE_NAME: label returned in API responses
    """

    geojson_path = Path(os.getenv("FINN_BYDEL_GEOJSON_PATH", str(DEFAULT_GEOJSON_PATH)))
    source_name = os.getenv("FINN_BYDEL_BOUNDARY_SOURCE_NAME", "GeoJSON borough boundaries")
    return BoroughService(
        address_resolver=create_address_resolver_from_env(),
        borough_lookup_service=BoroughLookupService(geojson_path, source_name=source_name),
    )


def get_runtime_config_from_env() -> RuntimeConfig:
    """Return the effective runtime configuration from environment variables."""

    return {
        "address_source": os.getenv("FINN_BYDEL_ADDRESS_SOURCE", "mock").strip().casefold(),
        "geojson_path": os.getenv("FINN_BYDEL_GEOJSON_PATH", str(DEFAULT_GEOJSON_PATH)),
        "boundary_source_name": os.getenv("FINN_BYDEL_BOUNDARY_SOURCE_NAME", "GeoJSON borough boundaries"),
    }
