from __future__ import annotations

import pytest

from wolt_mcp.client import _extract_venues
from wolt_mcp.tools.ranking import rank_venues, score_venue


def test_score_bounds():
    from wolt_mcp.models import Venue

    perfect = Venue(id="x", slug="x", name="X", rating=5.0, delivery_min=0, price_range=1)
    awful = Venue(id="y", slug="y", name="Y", rating=3.0, delivery_min=90, price_range=4)

    assert score_venue(perfect) == pytest.approx(1.0)
    assert 0.0 <= score_venue(awful) < 0.3


def test_rank_orders_pizza_roma_last(search_venues_payload):
    """Pizza Roma's slow 45-min delivery and middling rating put it last."""
    venues = _extract_venues(search_venues_payload)
    online = [v for v in venues if v.online]
    ranked = rank_venues(online)

    assert ranked[-1].slug == "pizza-roma"
    # SaSaZu and Wok in the Box trade places depending on the price-vs-rating
    # weighting; both should outrank Pizza Roma.
    top_two = {v.slug for v in ranked[:2]}
    assert top_two == {"sasazu", "wok-in-the-box"}


def test_budget_penalty():
    from wolt_mcp.models import Venue

    a = Venue(id="a", slug="a", name="A", rating=4.5, delivery_min=20, price_range=2, min_order=10000)
    b = Venue(id="b", slug="b", name="B", rating=4.5, delivery_min=20, price_range=2, min_order=50000)

    s_a = score_venue(a, budget=20000)
    s_b = score_venue(b, budget=20000)
    assert s_a > s_b
