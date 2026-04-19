from __future__ import annotations

import httpx
import pytest
import respx

from wolt_mcp.cache import TTLCache
from wolt_mcp.client import WOLT_API, WoltClient
from wolt_mcp.tools.search import filter_items, filter_venues


@pytest.fixture
def client(tmp_path) -> WoltClient:
    cache = TTLCache(path=tmp_path / "cache.sqlite")
    return WoltClient(
        cache=cache,
        http=httpx.AsyncClient(base_url=WOLT_API, timeout=5.0),
    )


@pytest.mark.asyncio
@respx.mock
async def test_search_venues_parses_payload(client, search_venues_payload):
    respx.post(f"{WOLT_API}/v1/pages/search").mock(
        return_value=httpx.Response(200, json=search_venues_payload)
    )

    venues = await client.search_venues(query="asian", lat=50.08, lon=14.43)

    assert len(venues) == 4
    sasazu = next(v for v in venues if v.slug == "sasazu")
    assert sasazu.rating == 4.6
    assert sasazu.delivery_min == 25
    assert sasazu.currency == "CZK"
    assert "asian" in sasazu.cuisine_types

    await client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_search_venues_uses_cache(client, search_venues_payload):
    route = respx.post(f"{WOLT_API}/v1/pages/search").mock(
        return_value=httpx.Response(200, json=search_venues_payload)
    )

    await client.search_venues(query="asian", lat=50.08, lon=14.43)
    await client.search_venues(query="asian", lat=50.08, lon=14.43)

    assert route.call_count == 1
    await client.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_search_items(client, search_items_payload):
    respx.post(f"{WOLT_API}/v1/pages/search").mock(
        return_value=httpx.Response(200, json=search_items_payload)
    )

    hits = await client.search_items(query="pad thai", lat=50.08, lon=14.43)

    assert {h.venue_slug for h in hits} == {"wok-in-the-box", "sasazu", "banh-mi-ba"}
    cheap = filter_items(hits, max_price=20000)
    assert {h.venue_slug for h in cheap} == {"wok-in-the-box"}
    await client.aclose()


def test_filter_venues_open_now_and_rating(search_venues_payload):
    from wolt_mcp.client import _extract_venues

    venues = _extract_venues(search_venues_payload)
    open_only = filter_venues(venues, open_now=True)
    assert all(v.online for v in open_only)
    assert "banh-mi-ba" not in {v.slug for v in open_only}

    asian_fast = filter_venues(venues, cuisine="asian", max_delivery_min=30, min_rating=4.5)
    assert {v.slug for v in asian_fast} == {"sasazu"}
