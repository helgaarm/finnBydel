"""High-level borough lookup orchestration service."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from finn_bydel.address_resolver import AddressResolver
from finn_bydel.borough_lookup import BoroughLookupService
from finn_bydel.models import Address, BoroughLookupResult

logger = logging.getLogger(__name__)


class BoroughService:
    """Resolve an address and return the borough it belongs to."""

    def __init__(
        self,
        address_resolver: AddressResolver,
        borough_lookup_service: BoroughLookupService,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.address_resolver = address_resolver
        self.borough_lookup_service = borough_lookup_service
        self.clock = clock or (lambda: datetime.now(UTC))

    def find_borough(self, address: Address) -> BoroughLookupResult:
        """Resolve address coordinates, look up borough, and return a result object."""

        logger.info("Finding borough for address", extra={"address": address})
        coordinate = self.address_resolver.resolve(address)
        borough = self.borough_lookup_service.find_borough(coordinate)
        calculated_at = self.clock()
        if calculated_at.tzinfo is None:
            calculated_at = calculated_at.replace(tzinfo=UTC)
        else:
            calculated_at = calculated_at.astimezone(UTC)

        return BoroughLookupResult(
            borough_code=borough.borough_code,
            borough_name=borough.borough_name,
            source=self.borough_lookup_service.source_name,
            calculated_at=calculated_at,
        )
