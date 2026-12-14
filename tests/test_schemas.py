"""Integrity rules on the content model: malformed patterns fail at import."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import (
    Actor,
    Category,
    EdgeKind,
    Fact,
    Fragment,
    Graph,
    GraphEdge,
    GraphNode,
    JavaFile,
    Lane,
    Message,
    NodeKind,
    Option,
    Pattern,
    Related,
    Reveal,
    Step,
    StepRole,
    Trace,
)

SOURCE = "public final class A {\n}\n"


def java(name: str = "A.java", source: str = SOURCE, changed=None) -> JavaFile:
    return JavaFile(name=name, source=source, changed_lines=changed or [1, 2])


def graph() -> Graph:
    return Graph(
        nodes=[
            GraphNode(
                id="A", label="A", kind=NodeKind.CLASS, col=0, row=0, role=StepRole.DECLARATION
            )
        ]
    )


def make_step(**overrides) -> Step:
    defaults = {
        "index": 1,
        "title": "Declare the class",
        "role": StepRole.DECLARATION,
        "explanation": "Start from the class that should exist once.",
        "files": [java()],
        "structure": graph(),
        "teaches": ["a-fact"],
    }
    defaults.update(overrides)
    return Step(**defaults)


def make_pattern(**overrides) -> Pattern:
    defaults = {
        "id": "demo",
        "name": "Demo",
        "category": Category.CREATIONAL,
        "intent": "Does a thing.",
        "when_to_use": ["When you need it."],
        "facts": [Fact(id="a-fact", text="Something true.")],
        "steps": [make_step()],
        "expected_output": "ok\n",
        "reference_url": "https://example.invalid",
    }
    defaults.update(overrides)
    return Pattern(**defaults)


def option(key: str, recommended: bool = False, source: str = SOURCE) -> Option:
    return Option(
        key=key,
        title=key.title(),
        explanation="why",
        files=[java(source=source)],
        structure=graph(),
        recommended=recommended,
    )


class TestJavaFile:
    @pytest.mark.parametrize("name", ["a.java", "A.txt", "A", "My File.java"])
    def test_rejects_non_java_names(self, name: str) -> None:
        with pytest.raises(ValidationError):
            java(name=name)

    def test_rejects_blank_source(self) -> None:
        with pytest.raises(ValidationError):
            java(source="   ")

    @pytest.mark.parametrize("line", [0, 3])
    def test_rejects_changed_lines_outside_the_file(self, line: int) -> None:
        with pytest.raises(ValidationError, match="outside"):
            java(changed=[line])


class TestGraph:
    def test_rejects_two_nodes_in_one_cell(self) -> None:
        node = {"kind": NodeKind.CLASS, "col": 0, "row": 0, "role": StepRole.DECLARATION}
        with pytest.raises(ValidationError, match="share a grid cell"):
            Graph(
                nodes=[
                    GraphNode(id="A", label="A", **node),
                    GraphNode(id="B", label="B", **node),
                ]
            )

    def test_rejects_edges_to_unknown_nodes(self) -> None:
        with pytest.raises(ValidationError, match="unknown node"):
            Graph(
                nodes=graph().nodes,
                edges=[GraphEdge(source="A", target="Z", kind=EdgeKind.HAS)],
            )


class TestStep:
    def test_accepts_a_valid_step(self) -> None:
        assert make_step().index == 1

    @pytest.mark.parametrize("field", ["title", "explanation"])
    def test_rejects_blank_text(self, field: str) -> None:
        with pytest.raises(ValidationError):
            make_step(**{field: "   "})

    def test_rejects_a_step_with_no_files(self) -> None:
        with pytest.raises(ValidationError, match="no Java files"):
            make_step(files=[])

    def test_rejects_the_same_file_twice(self) -> None:
        with pytest.raises(ValidationError, match="twice"):
            make_step(files=[java(), java()])

    def test_rejects_a_one_option_fork(self) -> None:
        with pytest.raises(ValidationError, match="at least two"):
            make_step(options=[option("a", recommended=True)])

    def test_rejects_a_fork_without_exactly_one_recommendation(self) -> None:
        with pytest.raises(ValidationError, match="exactly one"):
            make_step(options=[option("a"), option("b")])

    def test_main_path_must_continue_from_the_recommended_option(self) -> None:
        other = "public final class A {\n    int x;\n}\n"
        with pytest.raises(ValidationError, match="recommended option"):
            make_step(options=[option("a", recommended=True, source=other), option("b")])


class TestPattern:
    def test_accepts_a_valid_pattern(self) -> None:
        assert make_pattern().id == "demo"

    @pytest.mark.parametrize("bad_id", ["Singleton", "two words", "9lives", "", "snake_case"])
    def test_rejects_non_slug_ids(self, bad_id: str) -> None:
        with pytest.raises(ValidationError):
            make_pattern(id=bad_id)

    def test_rejects_non_contiguous_steps(self) -> None:
        with pytest.raises(ValidationError, match="must be numbered"):
            make_pattern(steps=[make_step(index=1), make_step(index=3)])

    def test_rejects_teaching_an_unknown_fact(self) -> None:
        with pytest.raises(ValidationError, match="teaches unknown"):
            make_pattern(steps=[make_step(teaches=["nope"])])

    def test_rejects_unknown_lanes(self) -> None:
        with pytest.raises(ValidationError, match="must name one of the lanes"):
            make_pattern(
                lanes=[Lane(id="product", title="Product")], steps=[make_step(lane="creator")]
            )

    def test_rejects_a_lane_when_none_are_declared(self) -> None:
        with pytest.raises(ValidationError, match="none exist"):
            make_pattern(steps=[make_step(lane="product")])

    def test_related_must_be_in_the_catalogue(self) -> None:
        with pytest.raises(ValidationError, match="catalogue"):
            Related(pattern_id="not-a-pattern", distinction="x")

    def test_related_cannot_be_itself(self) -> None:
        with pytest.raises(ValidationError, match="itself"):
            make_pattern(
                id="singleton", related=[Related(pattern_id="singleton", distinction="x")]
            )

    def test_example_url_must_sit_under_the_reference(self) -> None:
        with pytest.raises(ValidationError, match="must sit under"):
            make_pattern(
                reference_url="https://example.invalid/a",
                example_url="https://elsewhere.invalid/b",
            )


class TestTrace:
    def trace(self, messages: int = 2) -> Trace:
        return Trace(
            actors=[
                Actor(id="a", label="a", type_name="A"),
                Actor(id="b", label="b", type_name="A"),
            ],
            messages=[Message(source="a", target="b", label="go()") for _ in range(messages)],
        )

    def test_messages_must_name_known_actors(self) -> None:
        with pytest.raises(ValidationError, match="unknown actor"):
            Trace(
                actors=[Actor(id="a", label="a", type_name="A")],
                messages=[Message(source="a", target="ghost", label="go()")],
            )

    def test_fragments_must_span_real_messages(self) -> None:
        with pytest.raises(ValidationError, match="invalid messages"):
            Trace(
                actors=self.trace().actors,
                messages=self.trace().messages,
                fragments=[Fragment(kind="loop", label="each", first=1, last=5)],
            )

    def test_trace_steps_need_a_trace(self) -> None:
        with pytest.raises(ValidationError, match="no trace"):
            make_pattern(steps=[make_step(reveal=Reveal.TRACE, trace_upto=1)])

    def test_the_whole_trace_must_be_revealed(self) -> None:
        with pytest.raises(ValidationError, match="never reveals"):
            make_pattern(
                trace=self.trace(2), steps=[make_step(reveal=Reveal.TRACE, trace_upto=1)]
            )

    def test_a_trace_step_must_reveal_something_new(self) -> None:
        steps = [
            make_step(index=1, reveal=Reveal.TRACE, trace_upto=2),
            make_step(index=2, reveal=Reveal.TRACE, trace_upto=2),
        ]
        with pytest.raises(ValidationError, match="reveals no new"):
            make_pattern(trace=self.trace(2), steps=steps)

    def test_messages_cannot_be_hidden_again(self) -> None:
        steps = [
            make_step(index=1, reveal=Reveal.TRACE, trace_upto=2),
            make_step(index=2, trace_upto=1),
        ]
        with pytest.raises(ValidationError, match="hides"):
            make_pattern(trace=self.trace(2), steps=steps)
