"""Filtering helpers applied on top of raw client results."""

from __future__ import annotations

from collections.abc import Iterable

from wolt_mcp.models import ItemSearchHit, Venue


def filter_venues(
    venues: Iterable[Venue],
    *,
    cuisine: str | None = None,
    max_delivery_min: int | None = None,
    min_rating: float | None = None,
    open_now: bool = True,
) -> list[Venue]:
    """Apply user-facing filters that the search endpoint does not support directly."""
    cuisine_lc = cuisine.lower() if cuisine else None
    out: list[Venue] = []
    for v in venues:
        if open_now and not v.online:
            continue
        if min_rating is not None and (v.rating is None or v.rating < min_rating):
            continue
        if max_delivery_min is not None and (v.delivery_min is None or v.delivery_min > max_delivery_min):
            continue
        if cuisine_lc is not None:
            tags = [t.lower() for t in v.cuisine_types]
            if cuisine_lc not in tags and not any(cuisine_lc in t for t in tags):
                continue
        out.append(v)
    return out


def filter_items(
    hits: Iterable[ItemSearchHit],
    *,
    max_price: int | None = None,
) -> list[ItemSearchHit]:
    out: list[ItemSearchHit] = []
    for h in hits:
        if max_price is not None and h.item.price > max_price:
            continue
        out.append(h)
    return out
