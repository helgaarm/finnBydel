"""HTTP API for address-to-borough lookup."""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from finn_bydel.address_resolver import AddressResolver
from finn_bydel.borough_service import BoroughService
from finn_bydel.config import DEFAULT_GEOJSON_PATH, create_borough_service_from_env, get_runtime_config_from_env
from finn_bydel.exceptions import (
    AddressNotFoundError,
    BoroughNotFoundError,
    InvalidGeoJSONError,
    MissingAddressFieldError,
)
from finn_bydel.models import Address

logger = logging.getLogger(__name__)


class AddressRequest(BaseModel):
    """Request body for borough lookup."""

    street_name: str = Field(..., min_length=1, examples=["Grenseveien"])
    house_number: str = Field(..., min_length=1, examples=["95"])
    postal_code: str = Field(..., min_length=1, examples=["0663"])
    municipality_number: str = Field(..., min_length=1, examples=["0301"])

    def to_domain(self) -> Address:
        """Convert the API request model to the domain model."""

        return Address(
            street_name=self.street_name,
            house_number=self.house_number,
            postal_code=self.postal_code,
            municipality_number=self.municipality_number,
        )


class BoroughLookupResponse(BaseModel):
    """Response body returned from borough lookup."""

    borough_code: str
    borough_name: str
    source: str
    calculated_at: datetime


def create_borough_service(
    address_resolver: AddressResolver | None = None,
    geojson_path: str = str(DEFAULT_GEOJSON_PATH),
    source_name: str = "GeoJSON borough boundaries",
) -> BoroughService:
    """Create the default service graph used by the API."""

    from finn_bydel.address_resolver import MockAddressResolver
    from finn_bydel.borough_lookup import BoroughLookupService

    return BoroughService(
        address_resolver=address_resolver or MockAddressResolver(),
        borough_lookup_service=BoroughLookupService(geojson_path, source_name=source_name),
    )


def create_app(borough_service: BoroughService | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""

    app = FastAPI(
        title="Finn Bydel API",
        description="Resolve Norwegian addresses to boroughs using address coordinates and GeoJSON boundaries.",
        version="0.1.0",
    )
    service = borough_service

    def get_borough_service() -> BoroughService:
        nonlocal service
        if service is None:
            try:
                service = create_borough_service_from_env()
            except InvalidGeoJSONError as exc:
                logger.exception("Configured GeoJSON is invalid")
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
        return service

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        """Return a simple readiness response."""

        return {"status": "ok"}

    @app.get("/config", tags=["health"])
    def config() -> dict[str, str]:
        """Return the active source configuration."""

        return get_runtime_config_from_env()

    @app.post(
        "/boroughs/lookup",
        response_model=BoroughLookupResponse,
        status_code=status.HTTP_200_OK,
        tags=["boroughs"],
    )
    def lookup_borough(
        request: AddressRequest,
        borough_service_dependency: BoroughService = Depends(get_borough_service),
    ) -> dict[str, object]:
        """Resolve an address and return its borough."""

        try:
            result = borough_service_dependency.find_borough(request.to_domain())
            return result.to_dict()
        except MissingAddressFieldError as exc:
            logger.info("Address request is missing required fields", exc_info=exc)
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        except AddressNotFoundError as exc:
            logger.info("Address was not found", exc_info=exc)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        except BoroughNotFoundError as exc:
            logger.info("Borough was not found for address coordinate", exc_info=exc)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        except InvalidGeoJSONError as exc:
            logger.exception("Configured GeoJSON is invalid")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc

    return app


app = create_app()
