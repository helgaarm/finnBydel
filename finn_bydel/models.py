"""Domain models used by the borough lookup services."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Address:
    """A Norwegian street address suitable for coordinate resolution."""

    street_name: str
    house_number: str
    postal_code: str
    municipality_number: str


@dataclass(frozen=True)
class AddressCoordinate:
    """WGS84 coordinate for an address.

    Longitude and latitude are stored separately because Shapely points use
    x/y ordering, which corresponds to longitude/latitude for EPSG:4326 data.
    """

    latitude: float
    longitude: float
    source: str


@dataclass(frozen=True)
class Borough:
    """A matched borough."""

    borough_code: str
    borough_name: str


@dataclass(frozen=True)
class BoroughLookupResult:
    """Result returned by the high-level borough lookup service."""

    borough_code: str
    borough_name: str
    source: str
    calculated_at: datetime

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary representation."""

        data = asdict(self)
        data["calculated_at"] = self.calculated_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        return data
