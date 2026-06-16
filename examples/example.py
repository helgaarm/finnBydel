"""Executable example for looking up a borough from an address."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finn_bydel import Address, BoroughLookupService, BoroughService, MockAddressResolver


def main() -> None:
    """Run a deterministic borough lookup example."""

    logging.basicConfig(level=logging.INFO)

    geojson_path = Path(__file__).resolve().parents[1] / "finn_bydel" / "data" / "sample_boroughs.geojson"
    service = BoroughService(
        address_resolver=MockAddressResolver(),
        borough_lookup_service=BoroughLookupService(geojson_path),
        clock=lambda: datetime(2026, 6, 15, 12, 0, 0, tzinfo=UTC),
    )

    address = Address(
        street_name="Grenseveien",
        house_number="95",
        postal_code="0663",
        municipality_number="0301",
    )

    result = service.find_borough(address)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
