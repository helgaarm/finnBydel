"""Tests for free boundary data source helpers."""

from finn_bydel.boundary_sources import NominatimBoroughBoundarySource


def test_nominatim_source_writes_expected_geojson() -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "display_name": "Bydel Testbydel, Oslo, Norway",
                    "category": "boundary",
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [10.0, 59.0],
                            [11.0, 59.0],
                            [11.0, 60.0],
                            [10.0, 60.0],
                            [10.0, 59.0],
                        ]
                    ],
                },
            }
        ],
    }

    source = NominatimBoroughBoundarySource(
        delay_seconds=0,
        fetch_json=lambda _url, _headers: payload,
    )
    output = source.download_oslo_boroughs(
        "tests/data/generated_boroughs.geojson",
        boroughs=[("99", "Testbydel")],
    )

    content = output.read_text(encoding="utf-8")
    assert '"borough_code": "99"' in content
    assert '"borough_name": "Testbydel"' in content
    assert '"attribution": "© OpenStreetMap contributors"' in content
