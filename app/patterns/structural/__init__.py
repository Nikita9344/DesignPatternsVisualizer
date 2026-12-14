"""Structural patterns: ways of assembling objects into larger structures."""

from __future__ import annotations

from app.patterns.structural.adapter import ADAPTER
from app.patterns.structural.bridge import BRIDGE
from app.patterns.structural.composite import COMPOSITE
from app.patterns.structural.decorator import DECORATOR
from app.patterns.structural.facade import FACADE
from app.patterns.structural.flyweight import FLYWEIGHT
from app.patterns.structural.proxy import PROXY
from app.schemas import Pattern

PATTERNS: list[Pattern] = [
    ADAPTER,
    BRIDGE,
    COMPOSITE,
    DECORATOR,
    FACADE,
    FLYWEIGHT,
    PROXY,
]
