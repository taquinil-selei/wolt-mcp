"""Session-scoped delivery location.

The MCP server is single-process and serves one client at a time over stdio,
so a module-level singleton is sufficient. If/when we add HTTP transport with
multiple concurrent clients, this should be reworked into a per-session store.
"""

from __future__ import annotations

import os

from wolt_mcp.errors import LocationNotSetError
from wolt_mcp.models import Location


class LocationContext:
    def __init__(self) -> None:
        self._current: Location | None = self._load_default()

    @staticmethod
    def _load_default() -> Location | None:
        lat = os.environ.get("WOLT_DEFAULT_LAT")
        lon = os.environ.get("WOLT_DEFAULT_LON")
        if lat and lon:
            try:
                return Location(lat=float(lat), lon=float(lon), label="default")
            except ValueError:
                return None
        return None

    def set(self, lat: float, lon: float, label: str | None = None) -> Location:
        self._current = Location(lat=lat, lon=lon, label=label)
        return self._current

    def get(self) -> Location | None:
        return self._current

    def require(self) -> Location:
        if self._current is None:
            raise LocationNotSetError(
                "No delivery location set. Call `set_location` first or set "
                "WOLT_DEFAULT_LAT / WOLT_DEFAULT_LON environment variables."
            )
        return self._current

    def clear(self) -> None:
        self._current = None
