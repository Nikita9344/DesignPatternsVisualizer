"""Rules every registered pattern must satisfy: the definition of done.

They run over the whole registry, so each new pattern is covered the moment it
is registered, with no new test code.
"""

from __future__ import annotations

import re

import pytest

from app import registry
from app.engine.java_structure import parse_snapshot
from app.patterns import FAMILIES
from app.schemas import Pattern, StepRole
from tests.conftest import every_snapshot


def test_registry_is_not_empty(patterns: list[Pattern]) -> None:
    assert patterns


def test_ids_are_unique(patterns: list[Pattern]) -> None:
    ids = [pattern.id for pattern in patterns]
    assert len(ids) == len(set(ids))


def test_get_returns_the_pattern(patterns: list[Pattern]) -> None:
    for pattern in patterns:
        assert registry.get(pattern.id) is pattern


def test_get_returns_none_for_unknown_id() -> None:
    assert registry.get("no-such-pattern") is None


def test_patterns_follow_the_catalogue_order(patterns: list[Pattern]) -> None:
    positions = [registry.CATALOG_ORDER[p.id] for p in patterns]
    assert positions == sorted(positions)


def test_every_registered_pattern_is_in_the_catalogue(patterns: list[Pattern]) -> None:
    for pattern in patterns:
        assert pattern.id in registry.CATALOG_ORDER, pattern.id


def test_summaries_match_the_patterns(patterns: list[Pattern]) -> None:
    summaries = registry.list_summaries()
    assert [s.id for s in summaries] == [p.id for p in patterns]
    assert [s.step_count for s in summaries] == [len(p.steps) for p in patterns]


def test_each_pattern_is_filed_under_its_own_family() -> None:
    for family, members in FAMILIES.items():
        for pattern in members:
            assert pattern.category.value == family, pattern.id


def test_duplicate_ids_are_rejected(patterns: list[Pattern]) -> None:
    with pytest.raises(registry.DuplicatePatternError, match="duplicate"):
        registry._index([patterns[0], patterns[0]])


class TestTeaching:
    def test_every_fact_is_taught_somewhere(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            taught = {fact for step in pattern.steps for fact in step.teaches}
            untaught = [fact.id for fact in pattern.facts if fact.id not in taught]
            assert not untaught, f"{pattern.id}: facts never taught {untaught}"

    def test_every_step_teaches_something(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            idle = [step.index for step in pattern.steps if not step.teaches]
            assert not idle, f"{pattern.id}: steps that teach nothing {idle}"

    def test_enough_steps_to_be_a_walkthrough(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            assert len(pattern.steps) >= 3, pattern.id

    def test_step_titles_are_unique(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            titles = [step.title for step in pattern.steps]
            assert len(titles) == len(set(titles)), pattern.id

    def test_opens_with_a_contract_or_the_problem(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            assert pattern.steps[0].role in (StepRole.DECLARATION, StepRole.PITFALL), (
                pattern.id
            )

    def test_related_patterns_are_listed_once(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            ids = [related.pattern_id for related in pattern.related]
            assert len(ids) == len(set(ids)), pattern.id


class TestSources:
    def test_cites_a_source_and_the_literature(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            assert pattern.reference_url.startswith("https://"), pattern.id
            assert pattern.further_reading, pattern.id

    def test_links_the_specific_page_not_just_the_site(self, patterns: list[Pattern]) -> None:
        # refactoring.guru's content usage policy asks for a hyperlink to the
        # specific page the material came from, so a bare domain is not enough.
        for pattern in patterns:
            if "refactoring.guru" in pattern.reference_url:
                tail = pattern.reference_url.split("refactoring.guru", 1)[1]
                assert tail.strip("/").count("/") >= 1, pattern.id


class TestCode:
    def test_java_lines_fit_the_code_panel(self, patterns: list[Pattern]) -> None:
        # 66 columns is what fits the code panel without horizontal scrolling,
        # measured in Chrome at 1280px and 1440px viewports.
        too_wide = [
            (label, file.name, line)
            for pattern in patterns
            for label, files in every_snapshot(pattern)
            for file in files
            for line in file.source.splitlines()
            if len(line) > 66
        ]
        assert not too_wide, f"Java lines wider than 66 columns: {too_wide}"

    def test_the_final_program_has_exactly_one_entry_point(
        self, patterns: list[Pattern]
    ) -> None:
        for pattern in patterns:
            files = {f.name: f.source for f in pattern.steps[-1].files}
            mains = [info.name for info in parse_snapshot(files) if info.has_main]
            assert len(mains) == 1, f"{pattern.id}: entry points {mains}"

    def test_every_type_appears_in_its_diagram(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            for step in pattern.steps:
                drawn = {node.id for node in step.structure.nodes}
                declared = {f.name.removesuffix(".java") for f in step.files}
                assert drawn == declared, (pattern.id, step.index)


class TestTrace:
    def test_actors_are_real_types(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            if not pattern.trace:
                continue
            types = {f.name[:-5] for f in pattern.steps[-1].files}
            for actor in pattern.trace.actors:
                assert actor.type_name in types, (pattern.id, actor.id)

    def test_code_refs_point_at_the_call_they_describe(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            if not pattern.trace:
                continue
            for position, message in enumerate(pattern.trace.messages):
                if not message.code_ref:
                    continue
                # Read the code as it stood when this message was first shown.
                step = next(s for s in pattern.steps if s.trace_upto > position)
                files = {f.name: f.source.splitlines() for f in step.files}
                token = re.sub(r"^new\s+", "", message.label).split("(")[0].strip()
                line = files[message.code_ref.file][message.code_ref.line - 1]
                assert token in line, (pattern.id, message.label, line)


class TestStateMachine:
    """A state diagram is drawn by hand, so it is checked against the Java."""

    def test_every_state_is_a_class(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            if not pattern.state_machine:
                continue
            files = {f.name for f in pattern.steps[-1].files}
            for node in pattern.state_machine.nodes:
                assert f"{node.id}.java" in files, (pattern.id, node.id)

    def test_arrows_match_the_transitions_in_the_code(self, patterns: list[Pattern]) -> None:
        for pattern in patterns:
            if not pattern.state_machine:
                continue
            sources = {f.name[:-5]: f.source for f in pattern.steps[-1].files}
            states = {node.id for node in pattern.state_machine.nodes}
            drawn = {
                (edge.source, edge.target, edge.label.removesuffix("()"))
                for edge in pattern.state_machine.edges
            }
            # A transition in code: a method of one state class returning a new
            # instance of another state class.
            in_code = set()
            for state in states:
                method = None
                for line in sources[state].splitlines():
                    found = re.match(r"\s+public \w+ (\w+)\(", line)
                    if found:
                        method = found.group(1)
                    for target in re.findall(r"new (\w+)\(", line):
                        if target in states:
                            in_code.add((state, target, method))
            assert drawn == in_code, (pattern.id, drawn ^ in_code)
