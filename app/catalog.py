"""The full catalogue of patterns this app is building towards.

Twenty-two Gang of Four patterns, in the grouping refactoring.guru's catalogue
uses. Patterns that are not implemented yet still live here, so a "related
pattern" link can name one before its walkthrough exists.
"""

from __future__ import annotations

from typing import NamedTuple


class CatalogEntry(NamedTuple):
    id: str
    name: str
    category: str


CATALOG: tuple[CatalogEntry, ...] = (
    CatalogEntry("factory-method", "Factory Method", "creational"),
    CatalogEntry("abstract-factory", "Abstract Factory", "creational"),
    CatalogEntry("builder", "Builder", "creational"),
    CatalogEntry("prototype", "Prototype", "creational"),
    CatalogEntry("singleton", "Singleton", "creational"),
    CatalogEntry("adapter", "Adapter", "structural"),
    CatalogEntry("bridge", "Bridge", "structural"),
    CatalogEntry("composite", "Composite", "structural"),
    CatalogEntry("decorator", "Decorator", "structural"),
    CatalogEntry("facade", "Facade", "structural"),
    CatalogEntry("flyweight", "Flyweight", "structural"),
    CatalogEntry("proxy", "Proxy", "structural"),
    CatalogEntry("chain-of-responsibility", "Chain of Responsibility", "behavioral"),
    CatalogEntry("command", "Command", "behavioral"),
    CatalogEntry("iterator", "Iterator", "behavioral"),
    CatalogEntry("mediator", "Mediator", "behavioral"),
    CatalogEntry("memento", "Memento", "behavioral"),
    CatalogEntry("observer", "Observer", "behavioral"),
    CatalogEntry("state", "State", "behavioral"),
    CatalogEntry("strategy", "Strategy", "behavioral"),
    CatalogEntry("template-method", "Template Method", "behavioral"),
    CatalogEntry("visitor", "Visitor", "behavioral"),
)

CATALOG_BY_ID = {entry.id: entry for entry in CATALOG}
