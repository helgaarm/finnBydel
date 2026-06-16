"""Address-to-borough lookup for Norwegian addresses."""

from typing import Any

from finn_bydel.models import Address, AddressCoordinate, Borough, BoroughLookupResult

__all__ = [
    "Address",
    "AddressCoordinate",
    "AddressResolver",
    "Borough",
    "BoroughLookupResult",
    "BoroughLookupService",
    "BoroughService",
    "KartverketAddressResolver",
    "MockAddressResolver",
]


def __getattr__(name: str) -> Any:
    """Lazily import services so model-only imports do not require GeoPandas."""

    if name in {"AddressResolver", "KartverketAddressResolver", "MockAddressResolver"}:
        from finn_bydel.address_resolver import AddressResolver, KartverketAddressResolver, MockAddressResolver

        return {
            "AddressResolver": AddressResolver,
            "KartverketAddressResolver": KartverketAddressResolver,
            "MockAddressResolver": MockAddressResolver,
        }[name]
    if name == "BoroughLookupService":
        from finn_bydel.borough_lookup import BoroughLookupService

        return BoroughLookupService
    if name == "BoroughService":
        from finn_bydel.borough_service import BoroughService

        return BoroughService
    raise AttributeError(f"module 'finn_bydel' has no attribute {name!r}")
