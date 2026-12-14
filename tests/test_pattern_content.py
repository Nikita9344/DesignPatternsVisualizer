"""Singleton-specific content checks.

The point of these is that the walkthrough still teaches the right thing after
an edit: the private constructor cannot quietly disappear, the double-checked
option cannot lose its volatile, and the trace must show one construction.
"""

from __future__ import annotations

from app.patterns.creational.singleton import SINGLETON
from app.schemas import Reveal, StepRole


def step_titled(fragment: str):
    for step in SINGLETON.steps:
        if fragment.lower() in step.title.lower():
            return step
    raise AssertionError(f"no Singleton step matching {fragment!r}")


def code(step, option: str = "") -> str:
    files = next(o.files for o in step.options if o.key == option) if option else step.files
    return files[0].source


def test_identity() -> None:
    assert SINGLETON.id == "singleton"
    assert SINGLETON.category.value == "creational"
    assert "exactly once" in SINGLETON.intent


def test_flow_covers_the_published_implementation_steps() -> None:
    # The source's steps: static field, creation method, lazy init, private
    # constructor, client calls the method.
    assert "private static AppConfig instance;" in code(step_titled("private static field"))
    assert "private AppConfig(" in code(step_titled("constructor"))
    assert step_titled("constructor").role is StepRole.PROTECTION
    assert step_titled("client code").role is StepRole.CLIENT


def test_naive_accessor_is_lazy_and_unsafe() -> None:
    source = code(step_titled("getInstance"))
    assert "if (instance == null)" in source
    assert "volatile" not in source and "synchronized" not in source


def test_thread_safety_is_a_three_way_fork_continuing_with_the_holder() -> None:
    fork = step_titled("thread-safe")
    assert [o.key for o in fork.options] == ["double-checked", "holder", "enum"]
    assert [o.key for o in fork.options if o.recommended] == ["holder"]

    dcl = code(fork, "double-checked")
    assert "private static volatile AppConfig instance;" in dcl
    assert "synchronized (AppConfig.class)" in dcl

    holder = code(fork, "holder")
    assert "Holder.INSTANCE" in holder
    assert "synchronized" not in holder and "volatile" not in holder

    assert code(fork, "enum").startswith("public enum AppConfig")


def test_diagram_shows_the_self_reference_until_the_holder_removes_it() -> None:
    field_step = step_titled("private static field").structure
    assert [(e.source, e.target, e.kind.value) for e in field_step.edges] == [
        ("AppConfig", "AppConfig", "has")
    ]
    holder = step_titled("thread-safe").structure
    assert all(edge.kind.value != "has" for edge in holder.edges)


def test_client_never_constructs_directly() -> None:
    main = code(step_titled("client code")).split("public static void main")[1]
    assert "getInstance()" in main
    assert "new AppConfig" not in main


def test_trace_constructs_once_and_returns_the_same_object() -> None:
    messages = SINGLETON.trace.messages
    creates = [m for m in messages if m.kind == "create"]
    assert len(creates) == 1
    calls = [m for m in messages if m.label == "getInstance()"]
    assert len(calls) == 2
    run_steps = [s for s in SINGLETON.steps if s.reveal is Reveal.TRACE]
    assert len(run_steps) == 2


def test_the_program_reports_one_instance() -> None:
    assert "Same object? true" in SINGLETON.expected_output


def test_pitfalls_name_the_known_costs() -> None:
    blob = " ".join(SINGLETON.pitfalls).lower()
    for expected in ("single responsibility", "unit test", "reflection", "thread"):
        assert expected in blob
