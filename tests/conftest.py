from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def search_venues_payload() -> dict[str, Any]:
    return load_fixture("search_venues.json")


@pytest.fixture
def search_items_payload() -> dict[str, Any]:
    return load_fixture("search_items.json")


@pytest.fixture
def menu_payload() -> dict[str, Any]:
    return load_fixture("menu.json")
