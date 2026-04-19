"""Venue-detail helpers (slug normalisation, status digest)."""

from __future__ import annotations

from wolt_mcp.models import Venue


def normalise_slug(slug: str) -> str:
    """Strip whitespace and any leading ``/`` from a slug; lowercase it."""
    return slug.strip().lstrip("/").lower()


def is_orderable(venue: Venue) -> bool:
    """Quick check used by ranking and cart preview."""
    return bool(venue.online)
