"""Tests for the FastAPI HTTP API."""

from fastapi.testclient import TestClient

from finn_bydel.api import create_app


def test_health_endpoint_returns_ok() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_config_endpoint_returns_source_configuration() -> None:
    client = TestClient(create_app())

    response = client.get("/config")

    assert response.status_code == 200
    assert response.json()["address_source"] == "mock"
    assert response.json()["geojson_path"].endswith("sample_boroughs.geojson")


def test_app_starts_even_when_configured_geojson_is_missing(monkeypatch) -> None:
    monkeypatch.setenv("FINN_BYDEL_GEOJSON_PATH", "missing-real-data.geojson")
    client = TestClient(create_app())

    config_response = client.get("/config")
    lookup_response = client.post(
        "/boroughs/lookup",
        json={
            "street_name": "Grenseveien",
            "house_number": "95",
            "postal_code": "0663",
            "municipality_number": "0301",
        },
    )

    assert config_response.status_code == 200
    assert lookup_response.status_code == 500
    assert "GeoJSON file does not exist" in lookup_response.json()["detail"]


def test_lookup_endpoint_returns_borough() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/boroughs/lookup",
        json={
            "street_name": "Grenseveien",
            "house_number": "95",
            "postal_code": "0663",
            "municipality_number": "0301",
        },
    )

    assert response.status_code == 200
    assert response.json()["borough_code"] == "02"
    assert response.json()["borough_name"] == "Gamle Oslo"
    assert response.json()["source"] == "GeoJSON borough boundaries"
    assert "calculated_at" in response.json()


def test_lookup_endpoint_returns_validation_error_for_missing_field() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/boroughs/lookup",
        json={
            "street_name": "Grenseveien",
            "house_number": "95",
            "postal_code": "0663",
        },
    )

    assert response.status_code == 422


def test_lookup_endpoint_returns_not_found_for_unknown_address() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/boroughs/lookup",
        json={
            "street_name": "Unknown",
            "house_number": "1",
            "postal_code": "0000",
            "municipality_number": "0301",
        },
    )

    assert response.status_code == 404
