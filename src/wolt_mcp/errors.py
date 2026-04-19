"""Domain-specific exceptions for wolt-mcp."""

from __future__ import annotations


class WoltError(Exception):
    """Base class for all wolt-mcp errors."""


class LocationNotSetError(WoltError):
    """Raised when a tool requires a location but none has been set this session."""


class VenueNotFoundError(WoltError):
    """Raised when a venue slug cannot be resolved."""

    def __init__(self, slug: str) -> None:
        super().__init__(f"Venue not found: {slug}")
        self.slug = slug


class WoltApiError(WoltError):
    """Raised when the upstream Wolt API returns an unexpected response."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Wolt API {status_code}: {message}")
        self.status_code = status_code
