"""Pattern content. Each module here defines exactly one ``Pattern`` object.

Adding a pattern means adding a module and listing it in ``ALL_PATTERNS``.
Nothing else in the app, and nothing in the frontend, needs to change.
"""

from __future__ import annotations

from app.patterns.abstract_factory import ABSTRACT_FACTORY
from app.patterns.builder import BUILDER
from app.patterns.factory_method import FACTORY_METHOD
from app.patterns.prototype import PROTOTYPE
from app.patterns.singleton import SINGLETON
from app.schemas import Pattern

ALL_PATTERNS: list[Pattern] = [
    FACTORY_METHOD,
    ABSTRACT_FACTORY,
    BUILDER,
    PROTOTYPE,
    SINGLETON,
]

__all__ = [
    "ABSTRACT_FACTORY",
    "ALL_PATTERNS",
    "BUILDER",
    "FACTORY_METHOD",
    "PROTOTYPE",
    "SINGLETON",
]
