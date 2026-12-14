"""Pattern content, one sub-package per Gang of Four family.

Each module defines exactly one ``Pattern``; each family's ``__init__`` lists
its patterns in ``PATTERNS``. Adding a pattern means adding a module to the
right family and listing it there. Nothing else in the app, and nothing in the
frontend, needs to change.
"""

from __future__ import annotations

from app.patterns import behavioral, creational, structural
from app.schemas import Pattern

FAMILIES = {
    "creational": creational.PATTERNS,
    "structural": structural.PATTERNS,
    "behavioral": behavioral.PATTERNS,
}

ALL_PATTERNS: list[Pattern] = [pattern for family in FAMILIES.values() for pattern in family]

__all__ = ["ALL_PATTERNS", "FAMILIES"]
