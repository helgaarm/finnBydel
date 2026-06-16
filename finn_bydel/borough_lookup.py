"""GeoJSON-backed point-in-polygon borough lookup."""

from __future__ import annotations

import logging
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point

from finn_bydel.exceptions import BoroughNotFoundError, InvalidGeoJSONError
from finn_bydel.models import AddressCoordinate, Borough

logger = logging.getLogger(__name__)


class BoroughLookupService:
    """Load borough boundaries from GeoJSON and find the polygon containing a coordinate."""

    REQUIRED_COLUMNS = {"borough_code", "borough_name", "geometry"}

    def __init__(self, geojson_path: str | Path, source_name: str = "GeoJSON borough boundaries") -> None:
        self.geojson_path = Path(geojson_path)
        self.source_name = source_name
        self._boroughs = self._load_boroughs(self.geojson_path)

    def find_borough(self, coordinate: AddressCoordinate) -> Borough:
        """Return the borough containing the provided WGS84 coordinate."""

        point = Point(coordinate.longitude, coordinate.latitude)
        logger.info(
            "Looking up borough for coordinate",
            extra={"latitude": coordinate.latitude, "longitude": coordinate.longitude},
        )

        matches = self._boroughs[self._boroughs.geometry.covers(point)]
        if matches.empty:
            raise BoroughNotFoundError(
                f"No borough boundary contains coordinate lat={coordinate.latitude}, lon={coordinate.longitude}"
            )

        first_match = matches.iloc[0]
        return Borough(
            borough_code=str(first_match["borough_code"]),
            borough_name=str(first_match["borough_name"]),
        )

    def _load_boroughs(self, geojson_path: Path) -> gpd.GeoDataFrame:
        if not geojson_path.exists():
            raise InvalidGeoJSONError(f"GeoJSON file does not exist: {geojson_path}")

        try:
            boroughs = gpd.read_file(geojson_path)
        except Exception as exc:
            raise InvalidGeoJSONError(f"Could not read GeoJSON file: {geojson_path}") from exc

        missing_columns = self.REQUIRED_COLUMNS.difference(boroughs.columns)
        if missing_columns:
            raise InvalidGeoJSONError(f"GeoJSON is missing required column(s): {', '.join(sorted(missing_columns))}")

        if boroughs.empty:
            raise InvalidGeoJSONError("GeoJSON contains no borough features")

        if boroughs.geometry.is_empty.any() or boroughs.geometry.isna().any():
            raise InvalidGeoJSONError("GeoJSON contains empty borough geometries")

        invalid_geometry = ~boroughs.geometry.is_valid
        if invalid_geometry.any():
            raise InvalidGeoJSONError("GeoJSON contains invalid borough geometries")

        if boroughs.crs is None:
            boroughs = boroughs.set_crs("EPSG:4326")
        elif boroughs.crs.to_epsg() != 4326:
            boroughs = boroughs.to_crs("EPSG:4326")

        logger.info("Loaded borough boundaries", extra={"geojson_path": str(geojson_path), "count": len(boroughs)})
        return boroughs
