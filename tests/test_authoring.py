"""The authoring API: snapshots, diffs, forks, derived diagrams, trace refs."""

from __future__ import annotations

import pytest

from app.engine.authoring import (
    AuthoringError,
    MessageSpec,
    OptionSpec,
    StepSpec,
    TraceSpec,
    build_pattern,
    changed_lines,
)
from app.schemas import Actor, Category, Fact, Lane, Reveal, StepRole

PRODUCT = "public interface Product {\n}\n"
WIDGET = "public class Widget implements Product {\n}\n"
WIDGET_V2 = "public class Widget implements Product {\n    private int size;\n}\n"
MAIN = (
    "public class Main {\n"
    "    public static void main(String[] args) {\n"
    "        Product p = new Widget();\n"
    "    }\n"
    "}\n"
)


def build(steps, **extra):
    fields = {
        "id": "demo",
        "name": "Demo",
        "category": Category.CREATIONAL,
        "intent": "x",
        "when_to_use": ["x"],
        "facts": [Fact(id="f", text="x")],
        "expected_output": "x\n",
        "reference_url": "https://example.invalid",
    }
    fields.update(extra)
    return build_pattern(steps=steps, **fields)


def spec(title, files=None, **kwargs):
    kwargs.setdefault("role", StepRole.DECLARATION)
    kwargs.setdefault("teaches", ("f",))
    return StepSpec(title=title, explanation="x", files=files or {}, **kwargs)


class TestDiff:
    def test_everything_is_new_against_nothing(self) -> None:
        assert changed_lines("", "a\nb") == [1, 2]

    def test_only_inserted_or_modified_lines(self) -> None:
        assert changed_lines("a\nc", "a\nb\nc") == [2]
        assert changed_lines("a\nb", "a\nB") == [2]
        assert changed_lines("a\nb", "a\nb") == []


class TestSnapshots:
    def test_files_accumulate_and_unchanged_files_have_no_highlights(self) -> None:
        pattern = build(
            [
                spec("product", {"Product.java": PRODUCT}),
                spec("widget", {"Widget.java": WIDGET}),
            ]
        )
        second = pattern.steps[1]
        assert [f.name for f in second.files] == ["Product.java", "Widget.java"]
        assert second.files[0].changed_lines == []
        assert second.files[1].changed_lines == [1, 2]

    def test_removing_a_file(self) -> None:
        pattern = build(
            [
                spec("product", {"Product.java": PRODUCT, "Widget.java": WIDGET}),
                StepSpec(
                    title="drop",
                    role=StepRole.PITFALL,
                    explanation="x",
                    remove=("Widget.java",),
                    teaches=("f",),
                ),
            ]
        )
        assert [f.name for f in pattern.steps[1].files] == ["Product.java"]

    def test_removing_a_missing_file_is_an_error(self) -> None:
        with pytest.raises(AuthoringError, match="does not exist"):
            build(
                [
                    StepSpec(
                        title="drop",
                        role=StepRole.PITFALL,
                        explanation="x",
                        remove=("Nope.java",),
                        teaches=("f",),
                    )
                ]
            )


class TestDiagrams:
    def test_nodes_and_edges_are_flagged_new_once(self) -> None:
        pattern = build(
            [
                spec("product", {"Product.java": PRODUCT}),
                spec("widget", {"Widget.java": WIDGET}, role=StepRole.IMPLEMENTATION),
                spec("grow", {"Widget.java": WIDGET_V2}, role=StepRole.CONNECTION),
            ]
        )
        step2, step3 = pattern.steps[1].structure, pattern.steps[2].structure
        widget2 = next(n for n in step2.nodes if n.id == "Widget")
        widget3 = next(n for n in step3.nodes if n.id == "Widget")
        assert widget2.is_new and widget2.role is StepRole.IMPLEMENTATION
        assert not widget3.is_new and widget3.role is StepRole.IMPLEMENTATION
        assert [m.text for m in widget3.members if m.is_new] == ["- size: int"]
        assert [e.is_new for e in step2.edges] == [True]
        assert [e.is_new for e in step3.edges] == [False]

    def test_nodes_keep_their_cell_as_the_diagram_grows(self) -> None:
        pattern = build(
            [
                spec("product", {"Product.java": PRODUCT}),
                spec("widget", {"Widget.java": WIDGET}),
            ]
        )
        first = {n.id: (n.col, n.row) for n in pattern.steps[0].structure.nodes}
        second = {n.id: (n.col, n.row) for n in pattern.steps[1].structure.nodes}
        assert first["Product"] == second["Product"]
        assert second["Product"][1] < second["Widget"][1], "contracts sit above classes"

    def test_lanes_become_columns(self) -> None:
        pattern = build(
            [
                spec("product", {"Product.java": PRODUCT}, lane="left"),
                spec("main", {"Widget.java": WIDGET, "Main.java": MAIN}, lane="right"),
            ],
            lanes=[Lane(id="left", title="Left"), Lane(id="right", title="Right")],
        )
        graph = pattern.steps[1].structure
        cols = {n.id: n.col for n in graph.nodes}
        assert cols["Product"] < cols["Widget"]
        assert [band.title for band in graph.lanes] == ["Left", "Right"]


class TestForks:
    def fork(self, recommended=("b",)):
        return spec(
            "choose",
            options=tuple(
                OptionSpec(
                    key=key,
                    title=key,
                    explanation="x",
                    files={"Widget.java": WIDGET if key == "a" else WIDGET_V2},
                    recommended=key in recommended,
                )
                for key in ("a", "b")
            ),
        )

    def test_main_path_continues_from_the_recommended_option(self) -> None:
        pattern = build([spec("product", {"Product.java": PRODUCT}), self.fork()])
        step = pattern.steps[1]
        widget = next(f for f in step.files if f.name == "Widget.java")
        assert "size" in widget.source
        assert [o.key for o in step.options] == ["a", "b"]
        assert all(o.structure.nodes for o in step.options)

    def test_fork_must_recommend_exactly_one(self) -> None:
        with pytest.raises(AuthoringError, match="exactly one"):
            build([spec("product", {"Product.java": PRODUCT}), self.fork(recommended=())])

    def test_fork_cannot_also_change_files_directly(self) -> None:
        bad = spec("choose", {"Widget.java": WIDGET}, options=self.fork().options)
        with pytest.raises(AuthoringError, match="only through its options"):
            build([spec("product", {"Product.java": PRODUCT}), bad])


class TestTrace:
    def steps(self):
        return [
            spec("all", {"Product.java": PRODUCT, "Widget.java": WIDGET, "Main.java": MAIN}),
            spec("run", reveal=Reveal.TRACE, trace_upto=1, role=StepRole.CLIENT),
        ]

    def trace(self, snippet: str) -> TraceSpec:
        actors = (
            Actor(id="m", label="main", type_name="Main"),
            Actor(id="w", label="w", type_name="Widget"),
        )
        return TraceSpec(
            actors=actors,
            messages=(
                MessageSpec(
                    "m", "w", "new Widget()", kind="create", at=("Main.java", snippet)
                ),
            ),
        )

    def test_snippets_resolve_to_line_numbers(self) -> None:
        pattern = build(self.steps(), trace=self.trace("new Widget()"))
        assert pattern.trace.messages[0].code_ref.line == 3

    def test_a_missing_snippet_is_an_error(self) -> None:
        with pytest.raises(AuthoringError, match="matches 0 lines"):
            build(self.steps(), trace=self.trace("new Gadget()"))

    def test_an_ambiguous_snippet_is_an_error(self) -> None:
        with pytest.raises(AuthoringError, match="matches 2 lines"):
            build(self.steps(), trace=self.trace("{"))

    def test_reveal_carries_forward(self) -> None:
        steps = [*self.steps(), spec("after", role=StepRole.PITFALL)]
        pattern = build(steps, trace=self.trace("new Widget()"))
        assert pattern.steps[2].trace_upto == 1


class TestLadder:
    """Two or more lanes: one column per lane, siblings stacked so pairs line up."""

    def build_ladder(self, **extra):
        files = {
            "Product.java": PRODUCT,
            "Widget.java": WIDGET,
            "Gadget.java": "public class Gadget implements Product {\n}\n",
        }
        return build(
            [spec("all", files, lane="left")],
            lanes=[Lane(id="left", title="Left"), Lane(id="right", title="Right")],
            **extra,
        )

    def test_siblings_stack_in_one_column(self) -> None:
        graph = self.build_ladder().steps[0].structure
        cells = {n.id: (n.col, n.row) for n in graph.nodes}
        assert cells["Widget"][0] == cells["Gadget"][0] == cells["Product"][0]
        assert cells["Product"][1] < cells["Widget"][1] < cells["Gadget"][1]

    def test_type_lanes_pin_a_type_to_a_lane(self) -> None:
        graph = self.build_ladder(type_lanes={"Gadget": "right"}).steps[0].structure
        cols = {n.id: n.col for n in graph.nodes}
        assert cols["Gadget"] > cols["Widget"]

    def test_type_lanes_must_name_a_real_lane(self) -> None:
        with pytest.raises(AuthoringError, match="unknown lane"):
            self.build_ladder(type_lanes={"Gadget": "middle"})
