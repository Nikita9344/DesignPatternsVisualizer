"""Behavioral patterns: ways objects communicate and share responsibility."""

from __future__ import annotations

from app.patterns.behavioral.chain_of_responsibility import CHAIN_OF_RESPONSIBILITY
from app.patterns.behavioral.command import COMMAND
from app.patterns.behavioral.iterator import ITERATOR
from app.patterns.behavioral.mediator import MEDIATOR
from app.patterns.behavioral.memento import MEMENTO
from app.patterns.behavioral.observer import OBSERVER
from app.patterns.behavioral.state import STATE
from app.patterns.behavioral.strategy import STRATEGY
from app.patterns.behavioral.template_method import TEMPLATE_METHOD
from app.patterns.behavioral.visitor import VISITOR
from app.schemas import Pattern

PATTERNS: list[Pattern] = [
    CHAIN_OF_RESPONSIBILITY,
    COMMAND,
    ITERATOR,
    MEDIATOR,
    MEMENTO,
    OBSERVER,
    STATE,
    STRATEGY,
    TEMPLATE_METHOD,
    VISITOR,
]
