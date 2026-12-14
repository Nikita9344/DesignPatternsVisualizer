"""Lookup over the available patterns.

This is the only module that knows which patterns exist. The API layer asks it
questions; the content modules do not know about it.
"""

from __future__ import annotations

from typing import Optional

from app.catalog import CATALOG
from app.patterns import ALL_PATTERNS
from app.schemas import Pattern, PatternSummary

CATEGORY_ORDER = ["creational", "structural", "behavioral"]
# The catalogue's order is a teaching order (Factory Method before Abstract
# Factory, which is built from it), so tabs follow it rather than the alphabet.
CATALOG_ORDER = {entry.id: position for position, entry in enumerate(CATALOG)}


class DuplicatePatternError(ValueError):
    """Raised at import time if two patterns claim the same id."""


def _index(patterns: list[Pattern]) -> dict[str, Pattern]:
    index: dict[str, Pattern] = {}
    for pattern in patterns:
        if pattern.id in index:
            raise DuplicatePatternError(f"duplicate pattern id: {pattern.id!r}")
        index[pattern.id] = pattern
    return index


_BY_ID = _index(ALL_PATTERNS)


def all_patterns() -> list[Pattern]:
    """Every registered pattern, in catalogue order."""
    return sorted(_BY_ID.values(), key=lambda pattern: CATALOG_ORDER[pattern.id])


def list_summaries() -> list[PatternSummary]:
    """Lightweight entries for the tab bar."""
    return [PatternSummary.from_pattern(pattern) for pattern in all_patterns()]


def get(pattern_id: str) -> Optional[Pattern]:
    """Return a pattern by id, or ``None`` if nothing is registered under it."""
    return _BY_ID.get(pattern_id)
