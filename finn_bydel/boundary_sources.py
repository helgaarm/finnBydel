"""Download free borough boundary data into local GeoJSON files."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from shapely.geometry import shape

from finn_bydel.exceptions import InvalidGeoJSONError

logger = logging.getLogger(__name__)

OSLO_BOROUGHS: tuple[tuple[str, str], ...] = (
    ("01", "Gamle Oslo"),
    ("02", "Grünerløkka"),
    ("03", "Sagene"),
    ("04", "St. Hanshaugen"),
    ("05", "Frogner"),
    ("06", "Ullern"),
    ("07", "Vestre Aker"),
    ("08", "Nordre Aker"),
    ("09", "Bjerke"),
    ("10", "Grorud"),
    ("11", "Stovner"),
    ("12", "Alna"),
    ("13", "Østensjø"),
    ("14", "Nordstrand"),
    ("15", "Søndre Nordstrand"),
)


class NominatimBoroughBoundarySource:
    """Download borough polygons from OpenStreetMap Nominatim.

    This is intended as a small, one-time data bootstrapper. Runtime lookups
    should use the downloaded GeoJSON file through BoroughLookupService.
    """

    def __init__(
        self,
        base_url: str = "https://nominatim.openstreetmap.org/search",
        user_agent: str = "finn-bydel/0.1 local-development",
        delay_seconds: float = 1.5,
        fetch_json: Callable[[str, dict[str, str]], dict[str, object]] | None = None,
    ) -> None:
        self.base_url = base_url
        self.user_agent = user_agent
        self.delay_seconds = delay_seconds
        self._fetch_json = fetch_json or self._default_fetch_json

    def download_oslo_boroughs(
        self,
        output_path: str | Path,
        boroughs: Iterable[tuple[str, str]] = OSLO_BOROUGHS,
    ) -> Path:
        """Download Oslo borough boundaries and write them as a GeoJSON FeatureCollection."""

        output = Path(output_path)
        features: list[dict[str, object]] = []

        for index, (borough_code, borough_name) in enumerate(boroughs):
            if index > 0:
                time.sleep(self.delay_seconds)

            logger.info("Downloading borough boundary", extra={"borough_name": borough_name})
            feature = self._download_borough_feature(borough_code, borough_name)
            features.append(feature)

        geojson = {
            "type": "FeatureCollection",
            "name": "oslo_boroughs_openstreetmap",
            "source": "OpenStreetMap via Nominatim",
            "license": "ODbL-1.0",
            "attribution": "© OpenStreetMap contributors",
            "features": features,
        }

        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(geojson, ensure_ascii=False, indent=2), encoding="utf-8")
        return output

    def _download_borough_feature(self, borough_code: str, borough_name: str) -> dict[str, object]:
        last_error: InvalidGeoJSONError | None = None
        queries = (
            f"{borough_name}, Oslo, Norway",
            f"{borough_name}, Oslo, Norge",
            f"Bydel {borough_name}, Oslo, Norway",
        )

        for query in queries:
            params = {
                "q": query,
                "format": "geojson",
                "polygon_geojson": "1",
                "addressdetails": "1",
                "limit": "5",
                "countrycodes": "no",
            }
            url = f"{self.base_url}?{urlencode(params)}"
            payload = self._fetch_json(url, {"User-Agent": self.user_agent})
            payload_candidates = payload.get("features")
            if isinstance(payload_candidates, list):
                try:
                    feature = self._select_boundary_feature(payload_candidates, borough_name)
                    break
                except InvalidGeoJSONError as exc:
                    last_error = exc
        else:
            raise last_error or InvalidGeoJSONError(f"Nominatim returned no GeoJSON features for {borough_name}")

        geometry = feature.get("geometry")
        if not isinstance(geometry, dict):
            raise InvalidGeoJSONError(f"Nominatim result has no geometry for {borough_name}")

        parsed_geometry = shape(geometry)
        if parsed_geometry.is_empty or not parsed_geometry.is_valid:
            raise InvalidGeoJSONError(f"Nominatim result has invalid geometry for {borough_name}")

        return {
            "type": "Feature",
            "properties": {
                "borough_code": borough_code,
                "borough_name": borough_name,
                "source": "OpenStreetMap via Nominatim",
            },
            "geometry": geometry,
        }

    def _select_boundary_feature(
        self,
        candidates: list[object],
        borough_name: str,
    ) -> dict[str, object]:
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            geometry = candidate.get("geometry")
            properties = candidate.get("properties") or {}
            if not isinstance(geometry, dict) or not isinstance(properties, dict):
                continue
            geometry_type = geometry.get("type")
            display_name = str(properties.get("display_name", ""))
            category = str(properties.get("category", ""))
            result_type = str(properties.get("type", ""))
            if (
                geometry_type in {"Polygon", "MultiPolygon"}
                and borough_name.casefold() in display_name.casefold()
                and (category in {"boundary", "place"} or result_type in {"administrative", "borough"})
            ):
                return candidate

        raise InvalidGeoJSONError(f"Could not find a polygon boundary for {borough_name}")

    def _default_fetch_json(self, url: str, headers: dict[str, str]) -> dict[str, object]:
        request = Request(url, headers=headers)
        last_error: Exception | None = None
        for _attempt in range(3):
            try:
                with urlopen(request, timeout=30) as response:
                    return json.loads(response.read().decode("utf-8"))
            except HTTPError as exc:
                last_error = exc
                if exc.code != 429:
                    break
                retry_after = exc.headers.get("Retry-After")
                sleep_seconds = float(retry_after) if retry_after and retry_after.isdigit() else 10.0
                logger.warning("Nominatim rate limit hit; retrying", extra={"sleep_seconds": sleep_seconds})
                time.sleep(sleep_seconds)
            except (URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                break
        raise InvalidGeoJSONError(f"Could not download boundary data from Nominatim: {url}") from last_error
