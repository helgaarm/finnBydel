"""Download real Oslo borough boundaries from OpenStreetMap/Nominatim."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finn_bydel.exceptions import InvalidGeoJSONError
from finn_bydel.boundary_sources import NominatimBoroughBoundarySource
from finn_bydel.config import DEFAULT_REAL_GEOJSON_PATH


def main() -> None:
    """Download borough boundaries into a local GeoJSON file."""

    parser = argparse.ArgumentParser(description="Download Oslo borough boundaries to GeoJSON.")
    parser.add_argument(
        "--output",
        default=str(DEFAULT_REAL_GEOJSON_PATH),
        help="Output GeoJSON path.",
    )
    parser.add_argument(
        "--user-agent",
        default="finn-bydel/0.1 local-development",
        help="Nominatim User-Agent. Set this to identify your app/contact.",
    )
    parser.add_argument(
        "--delay-seconds",
        default=2.0,
        type=float,
        help="Delay between Nominatim requests.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    try:
        output = NominatimBoroughBoundarySource(
            user_agent=args.user_agent,
            delay_seconds=args.delay_seconds,
        ).download_oslo_boroughs(args.output)
    except InvalidGeoJSONError as exc:
        print(str(exc), file=sys.stderr)
        print("If this says HTTP Error 429, wait a few minutes and rerun with --delay-seconds 3.", file=sys.stderr)
        raise SystemExit(1) from exc

    print(output)


if __name__ == "__main__":
    main()
