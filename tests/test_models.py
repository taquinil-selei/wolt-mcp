from __future__ import annotations

from wolt_mcp.models import Menu


def test_menu_from_api(menu_payload):
    menu = Menu.from_api(menu_payload, venue_slug="mekac")

    assert menu.venue_slug == "mekac"
    assert menu.currency == "CZK"
    assert {c.name for c in menu.categories} == {"Burgers", "Sides"}

    double = next(i for i in menu.items if i.id == "i-double-royal")
    assert double.price == 18900
    assert double.options[0].name == "Extra cheese"
    assert double.options[0].price == 1500
