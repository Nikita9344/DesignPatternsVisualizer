"""Shared fixtures."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.registry import all_patterns
from app.schemas import JavaFile, Pattern


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def patterns() -> list[Pattern]:
    return all_patterns()


def every_snapshot(pattern: Pattern) -> list[tuple[str, list[JavaFile]]]:
    """(label, files) for every step's main path and every fork option."""
    snapshots = []
    for step in pattern.steps:
        snapshots.append((f"{pattern.id} step {step.index}", step.files))
        for option in step.options:
            snapshots.append((f"{pattern.id} step {step.index} [{option.key}]", option.files))
    return snapshots
