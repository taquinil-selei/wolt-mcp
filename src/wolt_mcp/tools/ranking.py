"""Weighted ranking for ``recommend_top``.

The score is a weighted sum of:
* rating (40%) — normalised so 3.5 → 0, 5.0 → 1
* delivery time (30%) — 0 min → 1, 60+ min → 0
* price tier (20%) — cheaper wins
* budget fit (10%) — penalises venues whose minimum order exceeds the budget

Weights live as module-level constants so they are easy to tweak from tests.
"""

from __future__ import annotations

from collections.abc import Iterable

from wolt_mcp.models import Venue

W_RATING = 0.4
W_DELIVERY = 0.3
W_PRICE = 0.2
W_BUDGET = 0.1

_PRICE_TIER_SCORE = {1: 1.0, 2: 0.7, 3: 0.4, 4: 0.1}


def score_venue(venue: Venue, *, budget: int | None = None) -> float:
    rating = venue.rating if venue.rating is not None else 4.0
    rating_s = max(0.0, min(1.0, (rating - 3.5) / 1.5))

    delivery = venue.delivery_min if venue.delivery_min is not None else 45
    delivery_s = max(0.0, min(1.0, 1 - delivery / 60))

    price_s = _PRICE_TIER_SCORE.get(venue.price_range or 0, 0.5)

    if budget is None or venue.min_order is None:
        budget_s = 1.0
    else:
        budget_s = 1.0 if venue.min_order <= budget else 0.3

    return (
        W_RATING * rating_s
        + W_DELIVERY * delivery_s
        + W_PRICE * price_s
        + W_BUDGET * budget_s
    )


def rank_venues(
    venues: Iterable[Venue],
    *,
    budget: int | None = None,
) -> list[Venue]:
    """Return ``venues`` sorted by descending score. Stable with respect to input order."""
    return sorted(venues, key=lambda v: score_venue(v, budget=budget), reverse=True)
