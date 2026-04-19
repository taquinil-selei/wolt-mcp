"""Pydantic models mirroring the subset of the Wolt API we consume.

Models use ``extra="ignore"`` so unknown fields from upstream do not break parsing.
Prices come from Wolt in minor currency units (e.g. 4500 = 45.00 CZK); we keep them
that way internally and expose helpers for formatted output.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


class Location(_Base):
    lat: float
    lon: float
    label: str | None = None


class Venue(_Base):
    """A restaurant / store as returned by the discovery endpoints."""

    id: str
    slug: str
    name: str
    online: bool = True
    rating: float | None = None
    delivery_min: int | None = Field(default=None, description="Estimated delivery time in minutes.")
    delivery_fee: int | None = Field(default=None, description="Delivery fee in minor currency units.")
    min_order: int | None = Field(default=None, description="Minimum basket value in minor currency units.")
    price_range: int | None = Field(default=None, ge=1, le=4)
    currency: str | None = None
    cuisine_types: list[str] = Field(default_factory=list)
    address: str | None = None
    city: str | None = None
    image_url: str | None = None

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> Venue:
        """Build a :class:`Venue` from a Wolt search result section item."""
        delivery = raw.get("estimate") or {}
        delivery_min = None
        if isinstance(delivery, dict):
            delivery_min = delivery.get("mean") or delivery.get("min")
        elif isinstance(delivery, int):
            delivery_min = delivery

        rating = None
        rating_obj = raw.get("rating")
        if isinstance(rating_obj, dict):
            rating = rating_obj.get("score")
        elif isinstance(rating_obj, (int, float)):
            rating = float(rating_obj)

        return cls(
            id=str(raw.get("id") or raw.get("venue_id") or raw.get("slug", "")),
            slug=str(raw.get("slug") or raw.get("id", "")),
            name=str(raw.get("name") or raw.get("title") or ""),
            online=bool(raw.get("online", True)),
            rating=rating,
            delivery_min=delivery_min,
            delivery_fee=raw.get("delivery_price_int") or raw.get("delivery_fee"),
            min_order=raw.get("min_order_no_surcharge") or raw.get("min_order"),
            price_range=raw.get("price_range"),
            currency=raw.get("currency"),
            cuisine_types=list(raw.get("tags") or raw.get("cuisine_types") or []),
            address=raw.get("address"),
            city=raw.get("city"),
            image_url=(raw.get("image") or {}).get("url") if isinstance(raw.get("image"), dict) else raw.get("image_url"),
        )


class MenuItemOption(_Base):
    id: str
    name: str
    price: int = 0


class MenuItem(_Base):
    id: str
    name: str
    description: str | None = None
    price: int = Field(description="Price in minor currency units.")
    currency: str | None = None
    image_url: str | None = None
    category_id: str | None = None
    available: bool = True
    options: list[MenuItemOption] = Field(default_factory=list)

    @classmethod
    def from_api(cls, raw: dict[str, Any], *, currency: str | None = None) -> MenuItem:
        return cls(
            id=str(raw.get("id", "")),
            name=str(raw.get("name", "")),
            description=raw.get("description"),
            price=int(raw.get("baseprice") or raw.get("price") or 0),
            currency=currency or raw.get("currency"),
            image_url=raw.get("image") if isinstance(raw.get("image"), str) else None,
            category_id=raw.get("category") or raw.get("category_id"),
            available=bool(raw.get("enabled", True)),
            options=[
                MenuItemOption(
                    id=str(o.get("id", "")),
                    name=str(o.get("name", "")),
                    price=int(o.get("price", 0)),
                )
                for o in raw.get("options", [])
                if isinstance(o, dict)
            ],
        )


class MenuCategory(_Base):
    id: str
    name: str
    description: str | None = None
    item_ids: list[str] = Field(default_factory=list)


class Menu(_Base):
    venue_slug: str
    currency: str
    categories: list[MenuCategory]
    items: list[MenuItem]

    @classmethod
    def from_api(cls, raw: dict[str, Any], *, venue_slug: str) -> Menu:
        currency = str(raw.get("currency") or "EUR")
        categories = [
            MenuCategory(
                id=str(c.get("id", "")),
                name=str(c.get("name", "")),
                description=c.get("description"),
                item_ids=[str(i) for i in c.get("item_ids", [])],
            )
            for c in raw.get("categories", [])
            if isinstance(c, dict)
        ]
        items = [
            MenuItem.from_api(i, currency=currency)
            for i in raw.get("items", [])
            if isinstance(i, dict)
        ]
        return cls(venue_slug=venue_slug, currency=currency, categories=categories, items=items)


class ItemSearchHit(_Base):
    """A single menu item match coming from the cross-venue item search endpoint."""

    venue_slug: str
    venue_name: str
    item: MenuItem
