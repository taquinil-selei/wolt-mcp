"""Cart preparation — Phase 2 stub.

The functions here will compute totals, fees and a Wolt deeplink for the user
to confirm in their app. Phase 1 leaves them unimplemented to keep the MVP
scope tight; see the README roadmap.
"""

from __future__ import annotations

from typing import NotRequired, TypedDict


class CartLine(TypedDict):
    item_id: str
    quantity: int
    options: NotRequired[list[str]]


def deeplink_for(venue_slug: str) -> str:
    """Return a Wolt app/website deeplink that opens the venue page."""
    return f"https://wolt.com/en/discovery/venue/{venue_slug}"
