"""HTTP client for the unofficial Wolt consumer API.

Endpoints used (none require authentication):
* ``POST /v1/pages/search``        — venue or item search by lat/lon
* ``GET  /v4/venues/slug/{slug}/menu/data`` — full menu for a venue
* ``GET  /v3/venues/slug/{slug}`` — venue metadata

The client is intentionally thin: it returns parsed Pydantic models and
delegates filtering and ranking to ``tools.search`` / ``tools.ranking``.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

from wolt_mcp.cache import TTLCache
from wolt_mcp.errors import VenueNotFoundError, WoltApiError
from wolt_mcp.models import ItemSearchHit, Menu, MenuItem, Venue

WOLT_API = "https://restaurant-api.wolt.com"
DEFAULT_HEADERS = {
    "User-Agent": "wolt-mcp/0.1 (+https://github.com/taquinil-selei/wolt-mcp)",
    "Accept": "application/json",
    "Accept-Language": "cs,en;q=0.9",
}

SEARCH_TTL = 5 * 60  # 5 minutes
MENU_TTL = 60 * 60  # 1 hour
VENUE_TTL = 15 * 60  # 15 minutes


class WoltClient:
    def __init__(
        self,
        *,
        cache: TTLCache | None = None,
        http: httpx.AsyncClient | None = None,
    ) -> None:
        timeout = httpx.Timeout(
            float(os.environ.get("WOLT_HTTP_TIMEOUT", "10")),
            connect=float(os.environ.get("WOLT_HTTP_CONNECT_TIMEOUT", "5")),
        )
        self._http = http or httpx.AsyncClient(
            base_url=WOLT_API,
            headers=DEFAULT_HEADERS,
            timeout=timeout,
            http2=True,
        )
        self._cache = cache or TTLCache()

    async def aclose(self) -> None:
        await self._http.aclose()
        self._cache.close()

    # ---------- venue search ----------

    async def search_venues(
        self,
        *,
        query: str | None,
        lat: float,
        lon: float,
        language: str = "cs",
    ) -> list[Venue]:
        key = f"search:venues:{round(lat, 4)}:{round(lon, 4)}:{(query or '').lower()}:{language}"
        cached = self._cache.get(key)
        if cached is not None:
            return [Venue.model_validate(v) for v in cached]

        data = await self._post_search(query=query or "", target="venues", lat=lat, lon=lon, language=language)
        venues = list(_extract_venues(data))
        self._cache.set(key, [v.model_dump() for v in venues], ttl_seconds=SEARCH_TTL)
        return venues

    # ---------- item search ----------

    async def search_items(
        self,
        *,
        query: str,
        lat: float,
        lon: float,
        language: str = "cs",
    ) -> list[ItemSearchHit]:
        key = f"search:items:{round(lat, 4)}:{round(lon, 4)}:{query.lower()}:{language}"
        cached = self._cache.get(key)
        if cached is not None:
            return [ItemSearchHit.model_validate(h) for h in cached]

        data = await self._post_search(query=query, target="items", lat=lat, lon=lon, language=language)
        hits = list(_extract_item_hits(data))
        self._cache.set(key, [h.model_dump() for h in hits], ttl_seconds=SEARCH_TTL)
        return hits

    # ---------- venue detail ----------

    async def get_venue(self, slug: str) -> Venue:
        key = f"venue:{slug}"
        cached = self._cache.get(key)
        if cached is not None:
            return Venue.model_validate(cached)

        resp = await self._http.get(f"/v3/venues/slug/{slug}")
        if resp.status_code == 404:
            raise VenueNotFoundError(slug)
        _raise_for_status(resp)
        body = resp.json()
        results = body.get("results") or []
        if not results:
            raise VenueNotFoundError(slug)
        venue = Venue.from_api(results[0])
        self._cache.set(key, venue.model_dump(), ttl_seconds=VENUE_TTL)
        return venue

    # ---------- menu ----------

    async def get_menu(self, slug: str, *, language: str = "cs") -> Menu:
        key = f"menu:{slug}:{language}"
        cached = self._cache.get(key)
        if cached is not None:
            return Menu.model_validate(cached)

        resp = await self._http.get(
            f"/v4/venues/slug/{slug}/menu/data",
            params={
                "unit_prices": "true",
                "show_weighted_items": "true",
                "show_subcategories": "true",
                "language": language,
            },
        )
        if resp.status_code == 404:
            raise VenueNotFoundError(slug)
        _raise_for_status(resp)
        menu = Menu.from_api(resp.json(), venue_slug=slug)
        self._cache.set(key, menu.model_dump(), ttl_seconds=MENU_TTL)
        return menu

    # ---------- internals ----------

    async def _post_search(
        self,
        *,
        query: str,
        target: str,
        lat: float,
        lon: float,
        language: str,
    ) -> dict[str, Any]:
        resp = await self._http.post(
            "/v1/pages/search",
            json={"q": query, "target": target, "lat": str(lat), "lon": str(lon)},
            headers={"Accept-Language": f"{language},en;q=0.9"},
        )
        _raise_for_status(resp)
        data: dict[str, Any] = resp.json()
        return data


def _raise_for_status(resp: httpx.Response) -> None:
    if resp.is_success:
        return
    raise WoltApiError(resp.status_code, resp.text[:500])


def _extract_venues(data: dict[str, Any]) -> list[Venue]:
    venues: list[Venue] = []
    for section in data.get("sections", []):
        for item in section.get("items", []):
            raw = item.get("venue") or item
            if not isinstance(raw, dict):
                continue
            if "slug" not in raw and "id" not in raw:
                continue
            venues.append(Venue.from_api(raw))
    return venues


def _extract_item_hits(data: dict[str, Any]) -> list[ItemSearchHit]:
    hits: list[ItemSearchHit] = []
    for section in data.get("sections", []):
        for item in section.get("items", []):
            venue_raw = item.get("venue") or {}
            menu_raw = item.get("item") or item
            if not isinstance(menu_raw, dict):
                continue
            venue_slug = str(venue_raw.get("slug") or item.get("venue_slug") or "")
            venue_name = str(venue_raw.get("name") or item.get("venue_name") or "")
            if not venue_slug:
                continue
            currency = venue_raw.get("currency") or item.get("currency")
            hits.append(
                ItemSearchHit(
                    venue_slug=venue_slug,
                    venue_name=venue_name,
                    item=MenuItem.from_api(menu_raw, currency=currency),
                )
            )
    return hits
