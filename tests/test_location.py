from __future__ import annotations

import pytest

from wolt_mcp.errors import LocationNotSetError
from wolt_mcp.location import LocationContext


def test_set_and_require(monkeypatch):
    monkeypatch.delenv("WOLT_DEFAULT_LAT", raising=False)
    monkeypatch.delenv("WOLT_DEFAULT_LON", raising=False)
    ctx = LocationContext()
    with pytest.raises(LocationNotSetError):
        ctx.require()
    ctx.set(50.0755, 14.4378, label="prague")
    loc = ctx.require()
    assert (loc.lat, loc.lon, loc.label) == (50.0755, 14.4378, "prague")


def test_default_from_env(monkeypatch):
    monkeypatch.setenv("WOLT_DEFAULT_LAT", "60.1699")
    monkeypatch.setenv("WOLT_DEFAULT_LON", "24.9384")
    ctx = LocationContext()
    loc = ctx.require()
    assert loc.lat == 60.1699
    assert loc.label == "default"
