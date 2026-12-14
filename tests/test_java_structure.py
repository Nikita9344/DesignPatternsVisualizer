"""The Java structure parser that class diagrams are derived from."""

from __future__ import annotations

import pytest

from app.engine.java_structure import (
    JavaParseError,
    parse_snapshot,
    parse_type,
    relations,
    strip_comments_and_strings,
)
from app.schemas import EdgeKind, NodeKind


def members(source: str, name: str = "A.java") -> list[str]:
    return [member.text for member in parse_type(name, source).members]


def edges(files: dict[str, str]) -> set[tuple[str, str, str, str]]:
    return {
        (r.source, r.target, r.kind.value, r.label) for r in relations(parse_snapshot(files))
    }


class TestCleanup:
    def test_strings_and_comments_are_blanked_but_lines_kept(self) -> None:
        source = 'a // new B(\nb = "new C(" /* new D(\n */ c'
        cleaned = strip_comments_and_strings(source)
        assert "new" not in cleaned
        assert cleaned.count("\n") == source.count("\n")


class TestTypes:
    @pytest.mark.parametrize(
        ("source", "kind"),
        [
            ("public interface A {\n}\n", NodeKind.INTERFACE),
            ("public abstract class A {\n}\n", NodeKind.ABSTRACT),
            ("public final class A {\n}\n", NodeKind.CLASS),
            ("public enum A {\n    X;\n}\n", NodeKind.ENUM),
        ],
    )
    def test_kinds(self, source: str, kind: NodeKind) -> None:
        assert parse_type("A.java", source).kind is kind

    def test_extends_and_implements_drop_generics(self) -> None:
        info = parse_type("A.java", "public class A extends B<C> implements D, E<F> {\n}\n")
        assert info.extends == ["B"]
        assert info.implements == ["D", "E"]

    def test_a_wrapped_header_is_read_whole(self) -> None:
        source = (
            "public class A extends B\n        implements C, D {\n\n    private int x;\n}\n"
        )
        info = parse_type("A.java", source)
        assert (info.extends, info.implements) == (["B"], ["C", "D"])
        assert [m.text for m in info.members] == ["- x: int"]

    def test_file_name_must_match_the_type(self) -> None:
        with pytest.raises(JavaParseError, match="must match"):
            parse_type("B.java", "public class A {\n}\n")

    def test_exactly_one_top_level_type(self) -> None:
        with pytest.raises(JavaParseError, match="exactly one"):
            parse_type("A.java", "class A {\n}\nclass B {\n}\n")


class TestMembers:
    def test_fields_methods_and_constructors_in_uml_style(self) -> None:
        source = (
            "public class A {\n"
            "    private static A instance;\n"
            "    protected int count = 0;\n"
            "    String tag;\n"
            "    private A(String name, int size) {\n"
            "    }\n"
            "    public static A get() {\n"
            "        return instance;\n"
            "    }\n"
            "    public void run() {\n"
            "    }\n"
            "}\n"
        )
        assert members(source) == [
            "- instance: A",
            "# count: int",
            "~ tag: String",
            "- A(name: String, size: int)",
            "+ get(): A",
            "+ run()",
        ]

    def test_interface_methods_are_public_and_abstract(self) -> None:
        info = parse_type("A.java", "public interface A {\n    String name();\n}\n")
        assert info.members[0].text == "+ name(): String"
        assert info.members[0].is_abstract

    def test_method_bodies_are_not_members(self) -> None:
        source = (
            "public class A {\n"
            "    void run() {\n"
            "        int local = 1;\n"
            "        if (local > 0) {\n"
            "            local++;\n"
            "        }\n"
            "    }\n"
            "}\n"
        )
        assert members(source) == ["~ run()"]

    def test_nested_class_is_one_member_and_its_insides_are_not(self) -> None:
        source = (
            "public class A {\n"
            "    private static final class Holder {\n"
            "        private static final A INSTANCE =\n"
            "            new A();\n"
            "    }\n"
            "}\n"
        )
        assert members(source) == ["- class Holder"]

    def test_multi_line_field_declaration(self) -> None:
        source = 'public class A {\n    private final String text =\n        "x";\n}\n'
        assert members(source) == ["- text: String"]

    def test_annotations_are_ignored(self) -> None:
        source = (
            "public class A {\n"
            "    @Override\n"
            "    public String toString() {\n"
            '        return "";\n'
            "    }\n"
            "}\n"
        )
        assert members(source) == ["+ toString(): String"]

    def test_enum_constants(self) -> None:
        source = "public enum A {\n    PLACED,\n    PAID;\n\n    void go() {\n    }\n}\n"
        assert members(source) == ["PLACED, PAID", "~ go()"]

    def test_main_marks_the_client(self) -> None:
        source = "public class A {\n    public static void main(String[] args) {\n    }\n}\n"
        assert parse_type("A.java", source).has_main

    def test_wrong_indentation_is_rejected_not_guessed(self) -> None:
        with pytest.raises(JavaParseError, match="four spaces"):
            parse_type("A.java", "public class A {\n  int x;\n}\n")


class TestRelations:
    def test_implements_and_extends(self) -> None:
        found = edges(
            {
                "Shape.java": "public interface Shape {\n}\n",
                "Base.java": "public abstract class Base implements Shape {\n}\n",
                "Leaf.java": "public class Leaf extends Base {\n}\n",
            }
        )
        assert ("Base", "Shape", "implements", "") in found
        assert ("Leaf", "Base", "extends", "") in found

    def test_has_and_has_many_and_self_reference(self) -> None:
        found = edges(
            {
                "Node.java": (
                    "import java.util.List;\n\n"
                    "public class Node {\n"
                    "    private Node parent;\n"
                    "    private final List<Node> children;\n"
                    "    private Node[] siblings;\n"
                    "    private String name;\n"
                    "}\n"
                ),
            }
        )
        assert found == {
            ("Node", "Node", "has", "parent"),
            ("Node", "Node", "has_many", "children"),
            ("Node", "Node", "has_many", "siblings"),
        }

    def test_creates_counts_code_but_not_strings_or_comments(self) -> None:
        found = edges(
            {
                "Factory.java": (
                    "public class Factory {\n"
                    "    // new Fake() is only a comment\n"
                    "    Product make() {\n"
                    '        String s = "new Fake()";\n'
                    "        return new Product();\n"
                    "    }\n"
                    "}\n"
                ),
                "Product.java": "public class Product {\n}\n",
                "Fake.java": "public class Fake {\n}\n",
            }
        )
        assert ("Factory", "Product", "creates", "creates") in found
        assert not any(target == "Fake" for _, target, _, _ in found)

    def test_unknown_types_make_no_edges(self) -> None:
        found = edges({"A.java": "public class A implements Runnable {\n    String s;\n}\n"})
        assert found == set()

    def test_edge_kinds_cover_the_schema(self) -> None:
        derived = {
            EdgeKind.IMPLEMENTS,
            EdgeKind.EXTENDS,
            EdgeKind.HAS,
            EdgeKind.HAS_MANY,
            EdgeKind.CREATES,
            EdgeKind.USES,
        }
        assert derived | {EdgeKind.TRANSITION} == set(EdgeKind)


CREATOR_SHAPE = {
    "Product.java": "public interface Product {\n\n    void use();\n}\n",
    "Widget.java": (
        "public class Widget implements Product {\n\n"
        "    @Override\n    public void use() {\n    }\n}\n"
    ),
    "Creator.java": (
        "public abstract class Creator {\n\n    protected abstract Product make();\n}\n"
    ),
    "WidgetCreator.java": (
        "public class WidgetCreator extends Creator {\n\n"
        "    @Override\n    protected Product make() {\n"
        "        return new Widget();\n    }\n}\n"
    ),
}


class TestUses:
    def test_a_signature_type_is_a_dependency(self) -> None:
        assert ("Creator", "Product", "uses", "uses") in edges(CREATOR_SHAPE)

    def test_an_inherited_dependency_is_not_redrawn(self) -> None:
        # WidgetCreator.make() also returns Product, but Creator already shows it.
        assert ("WidgetCreator", "Product", "uses", "uses") not in edges(CREATOR_SHAPE)

    def test_a_stronger_link_suppresses_uses(self) -> None:
        found = edges(
            {
                "Part.java": "public class Part {\n}\n",
                "Car.java": (
                    "public class Car {\n\n    private Part part;\n\n"
                    "    void fit(Part part) {\n    }\n}\n"
                ),
            }
        )
        assert found == {("Car", "Part", "has", "part")}

    def test_parameters_count_and_self_does_not(self) -> None:
        found = edges(
            {
                "Order.java": "public class Order {\n}\n",
                "Desk.java": (
                    "public class Desk {\n\n    void take(Order order) {\n    }\n\n"
                    "    Desk copy() {\n        return this;\n    }\n}\n"
                ),
            }
        )
        assert found == {("Desk", "Order", "uses", "uses")}
