$ErrorActionPreference = "Stop"

$geoJsonPath = "finn_bydel/data/oslo_boroughs_osm.geojson"

if (-not (Test-Path $geoJsonPath)) {
    Write-Host "Missing $geoJsonPath"
    Write-Host "Download it first with:"
    Write-Host 'python scripts/download_oslo_boroughs.py --user-agent "finn-bydel/0.1 your-email@example.com"'
    exit 1
}

$env:FINN_BYDEL_ADDRESS_SOURCE = "kartverket"
$env:FINN_BYDEL_GEOJSON_PATH = $geoJsonPath
$env:FINN_BYDEL_BOUNDARY_SOURCE_NAME = "OpenStreetMap/Nominatim borough boundaries"

python -m uvicorn finn_bydel.api:app --reload
