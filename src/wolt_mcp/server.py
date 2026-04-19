"""MCP server entry point.

Registers the Phase 1 read-only toolset against the unofficial Wolt consumer API.
Tool bodies stay thin: they translate MCP input into client calls + ranking helpers.
"""

from __future__ import annotations

import os
from typing import Any

from mcp.server.fastmcp import FastMCP

from wolt_mcp.client import WoltClient
from wolt_mcp.location import LocationContext
from wolt_mcp.tools.cart import deeplink_for
from wolt_mcp.tools.ranking import rank_venues
from wolt_mcp.tools.search import filter_items, filter_venues
from wolt_mcp.tools.venue import normalise_slug

mcp = FastMCP("wolt-mcp")
client = WoltClient()
location_ctx = LocationContext()


@mcp.tool()
async def set_location(lat: float, lon: float, label: str | None = None) -> dict[str, Any]:
    """Set the delivery location for this session.

    Subsequent search/recommendation calls operate around this point. If the
    ``WOLT_DEFAULT_LAT`` / ``WOLT_DEFAULT_LON`` env vars are set, they seed the
    initial value and this tool overrides them for the running session only.
    """
    loc = location_ctx.set(lat, lon, label)
    return {"ok": True, "lat": loc.lat, "lon": loc.lon, "label": loc.label}


@mcp.tool()
async def search_venues(
    query: str | None = None,
    cuisine: str | None = None,
    max_delivery_min: int | None = None,
    min_rating: float | None = None,
    open_now: bool = True,
    limit: int = 20,
    language: str = "cs",
) -> list[dict[str, Any]]:
    """Search Wolt venues near the current session location.

    ``query`` is free-text (restaurant name or dish). ``cuisine`` is matched
    against venue tags client-side because the upstream search does not always
    expose it as a filter.
    """
    loc = location_ctx.require()
    raw = await client.search_venues(query=query or cuisine, lat=loc.lat, lon=loc.lon, language=language)
    filtered = filter_venues(
        raw,
        cuisine=cuisine,
        max_delivery_min=max_delivery_min,
        min_rating=min_rating,
        open_now=open_now,
    )
    return [v.model_dump() for v in filtered[:limit]]


@mcp.tool()
async def get_venue(venue_slug: str) -> dict[str, Any]:
    """Fetch full details for a venue by its slug."""
    venue = await client.get_venue(normalise_slug(venue_slug))
    return venue.model_dump()


@mcp.tool()
async def get_menu(venue_slug: str, language: str = "cs") -> dict[str, Any]:
    """Fetch the full menu (categories + items + prices) for a venue.

    Prices are returned in minor currency units (e.g. ``4500`` = 45.00 CZK).
    """
    menu = await client.get_menu(normalise_slug(venue_slug), language=language)
    return menu.model_dump()


@mcp.tool()
async def search_items(
    query: str,
    max_price: int | None = None,
    language: str = "cs",
    limit: int = 30,
) -> list[dict[str, Any]]:
    """Search individual menu items across nearby venues.

    Use this for queries like "cheapest pad thai" or "vegan burger under 250 CZK".
    ``max_price`` is in minor currency units.
    """
    loc = location_ctx.require()
    hits = await client.search_items(query=query, lat=loc.lat, lon=loc.lon, language=language)
    filtered = filter_items(hits, max_price=max_price)
    return [h.model_dump() for h in filtered[:limit]]


@mcp.tool()
async def recommend_top(
    cuisine: str | None = None,
    max_delivery_min: int = 40,
    min_rating: float = 4.0,
    max_budget: int | None = None,
    n: int = 5,
    language: str = "cs",
) -> list[dict[str, Any]]:
    """Return the top N venues matching user criteria, ranked by a weighted score.

    Combines a broad search (open venues only) with the heuristic in
    :mod:`wolt_mcp.tools.ranking`. Each result includes a Wolt deeplink the
    user can open to confirm the order manually.
    """
    loc = location_ctx.require()
    raw = await client.search_venues(query=cuisine, lat=loc.lat, lon=loc.lon, language=language)
    candidates = filter_venues(
        raw,
        cuisine=cuisine,
        max_delivery_min=max_delivery_min,
        min_rating=min_rating,
        open_now=True,
    )
    ranked = rank_venues(candidates, budget=max_budget)[:n]
    return [{**v.model_dump(), "deeplink": deeplink_for(v.slug)} for v in ranked]


def main() -> None:
    """Entry point exposed via the ``wolt-mcp`` console script."""
    # Loading env vars is left to the host (Claude Desktop, shell, systemd…)
    # but we expose this hook for tests / future expansion.
    _ = os.environ
    mcp.run()


if __name__ == "__main__":
    main()
