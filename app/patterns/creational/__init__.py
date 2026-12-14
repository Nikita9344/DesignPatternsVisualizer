"""Creational patterns: ways of creating objects."""

from __future__ import annotations

from app.patterns.creational.abstract_factory import ABSTRACT_FACTORY
from app.patterns.creational.builder import BUILDER
from app.patterns.creational.factory_method import FACTORY_METHOD
from app.patterns.creational.prototype import PROTOTYPE
from app.patterns.creational.singleton import SINGLETON
from app.schemas import Pattern

PATTERNS: list[Pattern] = [
    FACTORY_METHOD,
    ABSTRACT_FACTORY,
    BUILDER,
    PROTOTYPE,
    SINGLETON,
]
