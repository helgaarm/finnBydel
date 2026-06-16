# Finn Bydel

Resolve Norwegian addresses to Oslo boroughs.

## Data Sources

- Address coordinates: Kartverket Adresse API, via `KartverketAddressResolver`.
- Borough boundaries: local GeoJSON. For real free data, run the downloader to create a local GeoJSON from OpenStreetMap/Nominatim.

The default mode still uses the mock resolver and sample GeoJSON so tests and examples work offline.

## Install

```powershell
python -m pip install -r requirements.txt
```

## Test

```powershell
python -m pytest -p no:cacheprovider
```

## Run With Mock Data

```powershell
python -m uvicorn finn_bydel.api:app --reload
```

## Download Real Borough Boundaries

Use this once to create `finn_bydel/data/oslo_boroughs_osm.geojson`.

```powershell
python scripts/download_oslo_boroughs.py --user-agent "finn-bydel/0.1 your-email@example.com" --delay-seconds 3
```

Nominatim requires a valid identifying `User-Agent`, modest request volume, and local caching. The app uses the downloaded file at runtime. If you get HTTP 429, wait a few minutes and rerun the same command.

## Run With Real Free Sources

First download the borough boundary file:

```powershell
python scripts/download_oslo_boroughs.py --user-agent "finn-bydel/0.1 your-email@example.com" --delay-seconds 3
```

This must create:

```text
finn_bydel/data/oslo_boroughs_osm.geojson
```

Then start the API in real-data mode:

```powershell
.\scripts\run_real_api.ps1
```

That script is equivalent to:

```powershell
$env:FINN_BYDEL_ADDRESS_SOURCE = "kartverket"
$env:FINN_BYDEL_GEOJSON_PATH = "finn_bydel/data/oslo_boroughs_osm.geojson"
$env:FINN_BYDEL_BOUNDARY_SOURCE_NAME = "OpenStreetMap/Nominatim borough boundaries"
python -m uvicorn finn_bydel.api:app --reload
```

Then call:

Open `http://127.0.0.1:8000/docs`, expand `POST /boroughs/lookup`, click `Try it out`, and use:

```json
{
  "street_name": "Hekkveien",
  "house_number": "18",
  "postal_code": "0751",
  "municipality_number": "0301"
}
```

Use `GET /config` to verify that `address_source` is `kartverket`. If it says `mock`, the API is still using only the built-in test address.

## API

- `GET /health`
- `GET /config`
- `POST /boroughs/lookup`
- `GET /docs`
