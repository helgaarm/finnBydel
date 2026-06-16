"""Application-specific exceptions for borough lookup."""


class BoroughLookupError(Exception):
    """Base exception for address and borough lookup errors."""


class MissingAddressFieldError(BoroughLookupError):
    """Raised when an address is missing one or more required fields."""


class AddressNotFoundError(BoroughLookupError):
    """Raised when an address cannot be resolved to coordinates."""


class BoroughNotFoundError(BoroughLookupError):
    """Raised when coordinates do not fall inside any known borough boundary."""


class InvalidGeoJSONError(BoroughLookupError):
    """Raised when a GeoJSON file cannot be loaded or lacks required data."""
