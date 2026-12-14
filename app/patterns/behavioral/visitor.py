"""The Visitor pattern, refactored into place one step at a time.

Facts are cross-checked against https://refactoring.guru/design-patterns/visitor
and grounded in the Gang of Four's original formulation. The example domain (tax
and packing notes across different kinds of cart item) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Lane, Related, Reveal, StepRole

ITEM_PLAIN = """\
public interface Item {

    long cents();
}
"""

ITEM = """\
public interface Item {

    long cents();

    void accept(ItemVisitor visitor);
}
"""

ACCEPT = """
    // Double dispatch: the item knows its own type, so it calls
    // the visit method meant for it.
    @Override
    public void accept(ItemVisitor visitor) {
        visitor.visit(this);
    }
"""


def _item(name: str, accepts: bool) -> str:
    return f"""\
public class {name} implements Item {{

    private final long cents;

    public {name}(long cents) {{
        this.cents = cents;
    }}

    @Override
    public long cents() {{
        return cents;
    }}
{ACCEPT if accepts else ""}}}
"""


ITEM_TYPES = ("Book", "Food", "Gadget")
ITEMS_PLAIN = {f"{name}.java": _item(name, accepts=False) for name in ITEM_TYPES}
ITEMS = {f"{name}.java": _item(name, accepts=True) for name in ITEM_TYPES}

TAX_REPORT = """\
import java.util.List;

public class TaxReport {

    // Asks each item what it is. A type left out of the chain is
    // silently taxed at nothing, and every other report has to
    // repeat the same chain.
    public long tax(List<Item> items) {
        long tax = 0;
        for (Item item : items) {
            if (item instanceof Food) {
                tax += item.cents() * 5 / 100;
            } else if (item instanceof Gadget) {
                tax += item.cents() * 20 / 100;
            }
        }
        return tax;
    }
}
"""

ITEM_VISITOR = """\
public interface ItemVisitor {

    // One method per item type. Java picks an overload at
    // compile time, which is why each item makes the call.
    void visit(Book book);

    void visit(Food food);

    void visit(Gadget gadget);
}
"""

TAX_VISITOR = """\
public class TaxVisitor implements ItemVisitor {

    private long cents;

    // Every tax rule, together in one class. The compiler makes
    // sure no item type is forgotten. Rates are illustrative.
    @Override
    public void visit(Book book) {
        // books are zero-rated
    }

    @Override
    public void visit(Food food) {
        cents += food.cents() * 5 / 100;
    }

    @Override
    public void visit(Gadget gadget) {
        cents += gadget.cents() * 20 / 100;
    }

    public long cents() {
        return cents;
    }
}
"""

PACKING_NOTES = """\
import java.util.ArrayList;
import java.util.List;

public class PackingNotes implements ItemVisitor {

    private final List<String> notes = new ArrayList<>();

    // A second operation, added without touching any item.
    @Override
    public void visit(Book book) {
        // nothing special
    }

    @Override
    public void visit(Food food) {
        notes.add("keep dry");
    }

    @Override
    public void visit(Gadget gadget) {
        notes.add("fragile");
    }

    public String text() {
        return String.join(", ", notes);
    }
}
"""

SHOP = """\
import java.util.List;

public class Shop {

    public static void main(String[] args) {
        List<Item> cart = List.of(
            new Book(1500), new Food(800), new Gadget(5000));

        TaxVisitor tax = new TaxVisitor();
        PackingNotes notes = new PackingNotes();
        for (Item item : cart) {
            item.accept(tax);
            item.accept(notes);
        }
        System.out.println("tax: " + tax.cents());
        System.out.println("notes: " + notes.text());
    }
}
"""

VISITOR = build_pattern(
    id="visitor",
    name="Visitor",
    category=Category.BEHAVIORAL,
    intent=(
        "Move an operation out of a family of classes into a separate visitor object, "
        "so new operations can be added without changing those classes."
    ),
    when_to_use=[
        "Many unrelated operations must run over a fixed set of types, and you keep "
        "writing instanceof chains for them.",
        "Operations change often but the set of types rarely does.",
        "You cannot, or should not, add every operation to the classes themselves.",
        "An operation must run over every element of a complex structure, such as a tree.",
        "A behaviour makes sense for only some classes of a hierarchy: the visitor "
        "implements just the relevant visit methods and leaves the rest empty.",
    ],
    pitfalls=[
        "Adding a new element type means changing every visitor.",
        "Visitors often need elements' internals, which pushes elements to expose more "
        "than they otherwise would.",
        "Double dispatch is unfamiliar, and harder to follow than a plain method call.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="elements", title="Elements"),
        Lane(id="visitors", title="Visitors"),
    ],
    type_lanes={
        "Shop": "client",
        "Item": "elements",
        "Book": "elements",
        "Food": "elements",
        "Gadget": "elements",
        "TaxReport": "visitors",
    },
    facts=[
        Fact(
            id="the-problem",
            text="instanceof chains silently skip types they forget, and every new "
            "operation repeats the chain.",
        ),
        Fact(
            id="visit-per-type",
            text="The visitor interface has one visit method per element type.",
        ),
        Fact(
            id="double-dispatch",
            text="item.accept(visitor) calls visitor.visit(this): what runs depends on "
            "both the item's type and the visitor's type (double dispatch).",
        ),
        Fact(
            id="operation-per-class",
            text="Each operation is one visitor class, with its logic for every element "
            "type in one place. A visitor can also accumulate a result as it goes, like "
            "a running total.",
        ),
        Fact(
            id="new-operations-easy",
            text="A new operation is a new visitor; the element classes stay unchanged.",
        ),
        Fact(
            id="new-types-hard",
            text="A new element type means adding a method to every visitor: Visitor "
            "suits stable types with changing operations.",
        ),
        Fact(
            id="encapsulation",
            text="Visitors often need element data, so elements may have to expose more "
            "than they otherwise would.",
        ),
        Fact(
            id="modern-java",
            text="In Java 21, a sealed interface with a pattern-matching switch is a "
            "lighter alternative; the compiler checks every type is handled.",
        ),
    ],
    related=[
        Related(
            pattern_id="composite",
            distinction="Visitors are often run over every node of a composite tree.",
        ),
        Related(
            pattern_id="iterator",
            distinction="An iterator walks a structure; a visitor is the operation run "
            "on each element. They are often used together.",
        ),
        Related(
            pattern_id="command",
            distinction="A visitor can be seen as a powerful command: its objects run "
            "operations over many different classes.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: an instanceof chain",
            role=StepRole.PITFALL,
            lane="visitors",
            explanation=(
                "The tax report asks each item what type it is. Books are not in the "
                "chain, so they are taxed at nothing; a new item type would be too, "
                "silently. Every other report over items repeats the same chain."
            ),
            files={"Item.java": ITEM_PLAIN, **ITEMS_PLAIN, "TaxReport.java": TAX_REPORT},
            teaches=("the-problem",),
        ),
        StepSpec(
            title="One visit method per item type",
            role=StepRole.DECLARATION,
            lane="visitors",
            explanation=(
                "ItemVisitor lists every item type, once each. A class that implements "
                "it must say what to do for books, food and gadgets: none can be "
                "forgotten."
            ),
            files={"ItemVisitor.java": ITEM_VISITOR},
            teaches=("visit-per-type",),
        ),
        StepSpec(
            title="Items accept a visitor",
            role=StepRole.CONNECTION,
            lane="elements",
            explanation=(
                "Each item gains one method, accept, which calls the visitor back with "
                "itself. Because the item knows its own type, the right visit method "
                "runs. This is the last change the item classes need."
            ),
            files={"Item.java": ITEM, **ITEMS},
            teaches=("double-dispatch",),
        ),
        StepSpec(
            title="Tax as a visitor",
            role=StepRole.IMPLEMENTATION,
            lane="visitors",
            explanation=(
                "Every tax rule moves into TaxVisitor, one method per item type, and "
                "the instanceof chain is deleted. Books now say explicitly that they "
                "are zero-rated."
            ),
            files={"TaxVisitor.java": TAX_VISITOR},
            remove=("TaxReport.java",),
            teaches=("operation-per-class",),
        ),
        StepSpec(
            title="A second operation, items untouched",
            role=StepRole.IMPLEMENTATION,
            lane="visitors",
            explanation=(
                "Packing notes are a brand-new operation. It is one new class; not a "
                "single item class changes."
            ),
            files={"PackingNotes.java": PACKING_NOTES},
            teaches=("new-operations-easy",),
        ),
        StepSpec(
            title="Run both operations over the cart",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Each item accepts both visitors. Tax comes to 1040 (nothing on the "
                "book, 40 on the food, 1000 on the gadget), and the notes read: keep "
                "dry, fragile."
            ),
            files={"Shop.java": SHOP},
            teaches=("operation-per-class",),
        ),
        StepSpec(
            title="Run it: the gadget picks the tax rule",
            role=StepRole.CLIENT,
            lane="elements",
            explanation=(
                "The loop holds an Item, not a Gadget, so it cannot choose a visit "
                "method itself. accept() runs in Gadget, where 'this' is a Gadget, so "
                "visit(Gadget) is chosen."
            ),
            reveal=Reveal.TRACE,
            trace_upto=2,
            teaches=("double-dispatch",),
        ),
        StepSpec(
            title="Run it: same item, another visitor",
            role=StepRole.CLIENT,
            lane="visitors",
            explanation=(
                "The same gadget accepts the packing visitor, and this time the call "
                "lands in PackingNotes. Two dispatches: once on the item's type, once "
                "on the visitor's."
            ),
            reveal=Reveal.TRACE,
            trace_upto=4,
            teaches=("double-dispatch",),
        ),
        StepSpec(
            title="Know which way it bends",
            role=StepRole.PITFALL,
            lane="elements",
            explanation=(
                "New operations are cheap, but a new item type means a new method in "
                "every visitor. Visitors also read item data, so items must expose it. "
                "In Java 21, a sealed Item with a pattern-matching switch is a lighter "
                "option the compiler also checks."
            ),
            teaches=("new-types-hard", "encapsulation", "modern-java"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="gadget", label=": Gadget", type_name="Gadget"),
            Actor(id="tax", label="tax : TaxVisitor", type_name="TaxVisitor"),
            Actor(id="notes", label="notes : PackingNotes", type_name="PackingNotes"),
        ),
        messages=(
            MessageSpec(
                "main",
                "gadget",
                "accept(tax)",
                at=("Shop.java", "item.accept(tax);"),
            ),
            MessageSpec(
                "gadget",
                "tax",
                "visit(this)",
                note="visit(Gadget): 20% of 5000",
                at=("Gadget.java", "visitor.visit(this);"),
            ),
            MessageSpec(
                "main",
                "gadget",
                "accept(notes)",
                at=("Shop.java", "item.accept(notes);"),
            ),
            MessageSpec(
                "gadget",
                "notes",
                "visit(this)",
                note="visit(Gadget): adds 'fragile'",
                at=("Gadget.java", "visitor.visit(this);"),
            ),
        ),
        fragments=(
            Fragment(kind="loop", label="each item (the gadget shown)", first=0, last=3),
        ),
    ),
    expected_output="tax: 1040\nnotes: keep dry, fragile\n",
    reference_url="https://refactoring.guru/design-patterns/visitor",
    example_url="https://refactoring.guru/design-patterns/visitor/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Visitor, from p. 331 - the original "
        "formulation, including the trade-off between adding operations and adding "
        "element types.",
    ],
)
