"""The Composite pattern, refactored into place one step at a time.

Content is cross-checked against https://refactoring.guru/design-patterns/composite
and grounded in the Gang of Four's original formulation. The example domain
(product bundles that contain products and other bundles) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Related, Reveal, StepRole

PRODUCT_PLAIN = """\
public class Product {

    private final String name;
    private final long priceCents;

    public Product(String name, long priceCents) {
        this.name = name;
        this.priceCents = priceCents;
    }

    public String name() {
        return name;
    }

    public long priceCents() {
        return priceCents;
    }
}
"""

BUNDLE_PLAIN = """\
import java.util.ArrayList;
import java.util.List;

public class Bundle {

    private final List<Object> items = new ArrayList<>();

    public void add(Object item) {
        items.add(item);
    }

    public List<Object> items() {
        return items;
    }
}
"""

CALCULATOR = """\
public class PriceCalculator {

    // Every operation on the cart needs this same type check
    // and recursion, and a new kind of item breaks all of them.
    long total(Object item) {
        if (item instanceof Product) {
            return ((Product) item).priceCents();
        }
        long sum = 0;
        for (Object child : ((Bundle) item).items()) {
            sum += total(child);
        }
        return sum;
    }
}
"""

CART_ITEM = """\
public interface CartItem {

    String name();

    long priceCents();
}
"""

PRODUCT = """\
public class Product implements CartItem {

    private final String name;
    private final long priceCents;

    public Product(String name, long priceCents) {
        this.name = name;
        this.priceCents = priceCents;
    }

    @Override
    public String name() {
        return name;
    }

    // A leaf does the real work.
    @Override
    public long priceCents() {
        return priceCents;
    }
}
"""

BUNDLE = """\
import java.util.ArrayList;
import java.util.List;

public class Bundle implements CartItem {

    private final String name;
    private final List<CartItem> items = new ArrayList<>();

    public Bundle(String name) {
        this.name = name;
    }

    // Child management lives on the container only.
    public Bundle add(CartItem item) {
        items.add(item);
        return this;
    }

    @Override
    public String name() {
        return name;
    }

    // A container delegates to its children and adds up
    // their answers, whether they are products or bundles.
    @Override
    public long priceCents() {
        long total = 0;
        for (CartItem item : items) {
            total += item.priceCents();
        }
        return total;
    }
}
"""

CART_ITEM_WITH_ADD = """\
public interface CartItem {

    String name();

    long priceCents();

    // Child management on the shared interface: uniform for
    // clients, but every leaf must implement it somehow.
    void add(CartItem item);
}
"""

PRODUCT_WITH_ADD = """\
public class Product implements CartItem {

    private final String name;
    private final long priceCents;

    public Product(String name, long priceCents) {
        this.name = name;
        this.priceCents = priceCents;
    }

    @Override
    public String name() {
        return name;
    }

    @Override
    public long priceCents() {
        return priceCents;
    }

    // A leaf cannot hold children, so this can only fail.
    @Override
    public void add(CartItem item) {
        throw new UnsupportedOperationException("not a bundle");
    }
}
"""

BUNDLE_WITH_ADD = """\
import java.util.ArrayList;
import java.util.List;

public class Bundle implements CartItem {

    private final String name;
    private final List<CartItem> items = new ArrayList<>();

    public Bundle(String name) {
        this.name = name;
    }

    @Override
    public void add(CartItem item) {
        items.add(item);
    }

    @Override
    public String name() {
        return name;
    }

    @Override
    public long priceCents() {
        long total = 0;
        for (CartItem item : items) {
            total += item.priceCents();
        }
        return total;
    }
}
"""

CART = """\
public class Cart {

    public static void main(String[] args) {
        CartItem mug = new Product("Mug", 800);
        Bundle teaSet = new Bundle("Tea set")
            .add(new Product("Teapot", 2400))
            .add(new Product("Green tea", 600));
        Bundle kit = new Bundle("Starter kit")
            .add(mug)
            .add(teaSet);

        // One call, whatever the shape underneath.
        for (CartItem item : new CartItem[] {mug, teaSet, kit}) {
            String line = item.name() + ": " + item.priceCents();
            System.out.println(line);
        }
    }
}
"""

BUNDLE_SUM_LINE = ("Bundle.java", "total += item.priceCents();")

COMPOSITE = build_pattern(
    id="composite",
    name="Composite",
    category=Category.STRUCTURAL,
    intent=(
        "Compose objects into trees of parts and wholes, and let clients treat a single "
        "object and a whole group the same way."
    ),
    when_to_use=[
        "Your model really is a tree: items that contain items, to any depth.",
        "Clients should not care whether they hold one item or a whole group of them.",
        "Operations naturally recurse: a group's answer is built from its members' answers.",
    ],
    pitfalls=[
        "If the model is not a tree, the pattern forces one onto it.",
        "When leaves and containers differ a lot, a shared interface gets bloated with "
        "methods that make sense for only one of them.",
        "Putting add/remove on the shared interface gives uniformity at the price of "
        "leaves that can only throw.",
    ],
    facts=[
        Fact(
            id="the-problem",
            text="Without a shared interface, every operation on a tree needs its own "
            "type checks and its own recursion.",
        ),
        Fact(
            id="tree-only",
            text="Use it only when the model genuinely is a tree of parts and wholes.",
        ),
        Fact(
            id="one-interface",
            text="Leaves and containers share one interface, so clients treat one item "
            "and a whole tree alike.",
        ),
        Fact(
            id="leaves-do-work",
            text="Leaves do the real work; containers delegate to their children and "
            "combine the results.",
        ),
        Fact(
            id="recursion",
            text="A container can hold other containers, so operations recurse down "
            "the tree without any extra code.",
        ),
        Fact(
            id="container-knows-interface",
            text="A container knows its children only through the component interface, "
            "never their concrete classes.",
        ),
        Fact(
            id="add-remove-placement",
            text="Child management on the shared interface is uniform but forces leaves "
            "to implement it; on the container alone it is type-safe.",
        ),
        Fact(
            id="bloated-interface",
            text="If leaves and containers differ too much, the common interface becomes "
            "overgeneralised.",
        ),
        Fact(
            id="vs-decorator",
            text="Decorator also wraps through the same interface, but exactly one child, "
            "and adds behaviour rather than combining results.",
        ),
    ],
    related=[
        Related(
            pattern_id="decorator",
            distinction="A decorator is like a composite with exactly one child that adds "
            "behaviour instead of combining children's results.",
        ),
        Related(
            pattern_id="iterator",
            distinction="An iterator can walk a composite tree without exposing how it is "
            "built.",
        ),
        Related(
            pattern_id="visitor",
            distinction="A visitor runs one operation across a whole composite tree, "
            "with code per node type.",
        ),
        Related(
            pattern_id="builder",
            distinction="Builders are a natural way to assemble complex trees step by step.",
        ),
        Related(
            pattern_id="chain-of-responsibility",
            distinction="A request can travel from a leaf up through its parents to the "
            "root of the tree, which is a chain of responsibility.",
        ),
        Related(
            pattern_id="flyweight",
            distinction="Shared leaf nodes of a big tree can be flyweights, to save memory.",
        ),
        Related(
            pattern_id="prototype",
            distinction="Designs that use Composite and Decorator heavily can clone "
            "whole structures with Prototype instead of rebuilding them.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: type checks and hand-written recursion",
            role=StepRole.PITFALL,
            explanation=(
                "A bundle can hold products and other bundles, so PriceCalculator checks "
                "the type of every item and recurses by hand. Every other operation on "
                "the cart (weight, tax, a description) would repeat the same checks, and "
                "a new kind of item would break them all."
            ),
            files={
                "Product.java": PRODUCT_PLAIN,
                "Bundle.java": BUNDLE_PLAIN,
                "PriceCalculator.java": CALCULATOR,
            },
            teaches=("the-problem", "tree-only"),
        ),
        StepSpec(
            title="One interface for parts and wholes",
            role=StepRole.DECLARATION,
            explanation=(
                "CartItem declares what every item in the tree can answer. A Product "
                "implements it directly: a leaf, doing the real work."
            ),
            files={"CartItem.java": CART_ITEM, "Product.java": PRODUCT},
            teaches=("one-interface", "leaves-do-work"),
        ),
        StepSpec(
            title="Containers hold components and delegate",
            role=StepRole.CONNECTION,
            explanation=(
                "A Bundle is a CartItem that holds other CartItems. Its price is the sum "
                "of its children's, and it neither knows nor cares which are products "
                "and which are bundles. PriceCalculator is no longer needed. The tabs "
                "compare where child management belongs."
            ),
            options=(
                OptionSpec(
                    key="on-container",
                    title="add() on the bundle only",
                    explanation=(
                        "Only containers can have children, so only they offer add(). "
                        "Type-safe: you cannot even try to add something to a product."
                    ),
                    files={"Bundle.java": BUNDLE},
                    remove=("PriceCalculator.java",),
                    recommended=True,
                ),
                OptionSpec(
                    key="on-interface",
                    title="add() on the shared interface",
                    explanation=(
                        "Every CartItem offers add(), so clients never need to know what "
                        "they hold. The price: Product must implement it too, and can only "
                        "throw. Uniformity at the cost of safety."
                    ),
                    files={
                        "CartItem.java": CART_ITEM_WITH_ADD,
                        "Product.java": PRODUCT_WITH_ADD,
                        "Bundle.java": BUNDLE_WITH_ADD,
                    },
                    remove=("PriceCalculator.java",),
                ),
            ),
            teaches=("leaves-do-work", "container-knows-interface", "add-remove-placement"),
        ),
        StepSpec(
            title="Bundles inside bundles",
            role=StepRole.CLIENT,
            explanation=(
                "A starter kit holds a mug and a whole tea set, which holds two products "
                "of its own. main asks each of the three for its price in exactly the "
                "same way."
            ),
            files={"Cart.java": CART},
            teaches=("recursion", "one-interface"),
        ),
        StepSpec(
            title="Run it: a leaf answers directly",
            role=StepRole.CLIENT,
            explanation=(
                "The kit loops over its items and asks the first, the mug, for its "
                "price. A product simply knows it: 800 cents."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("leaves-do-work",),
        ),
        StepSpec(
            title="Run it: a container recurses",
            role=StepRole.CLIENT,
            explanation=(
                "The second item is the tea set, a bundle, so the same call recurses one "
                "level down and comes back with 3000. The kit adds it to the mug's 800 "
                "and returns 3800, never having checked a type."
            ),
            reveal=Reveal.TRACE,
            trace_upto=10,
            teaches=("recursion", "container-knows-interface"),
        ),
        StepSpec(
            title="Know when it fits",
            role=StepRole.PITFALL,
            explanation=(
                "Composite earns its keep only when the model really is a tree. When "
                "leaves and containers share little, the common interface fills with "
                "methods half the classes cannot honour. And if you only ever wrap one "
                "child to add behaviour, you want Decorator instead."
            ),
            teaches=("tree-only", "bloated-interface", "vs-decorator"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Cart"),
            Actor(id="kit", label="kit : Bundle", type_name="Bundle"),
            Actor(id="mug", label="mug : Product", type_name="Product"),
            Actor(id="tea-set", label="teaSet : Bundle", type_name="Bundle"),
            Actor(id="teapot", label="teapot : Product", type_name="Product"),
            Actor(id="tea", label="tea : Product", type_name="Product"),
        ),
        messages=(
            MessageSpec(
                "main",
                "kit",
                "priceCents()",
                at=("Cart.java", 'String line = item.name() + ": " + item.priceCents();'),
            ),
            MessageSpec("kit", "mug", "priceCents()", at=BUNDLE_SUM_LINE),
            MessageSpec("mug", "kit", "800", kind="return"),
            MessageSpec("kit", "tea-set", "priceCents()", at=BUNDLE_SUM_LINE),
            MessageSpec("tea-set", "teapot", "priceCents()", at=BUNDLE_SUM_LINE),
            MessageSpec("teapot", "tea-set", "2400", kind="return"),
            MessageSpec("tea-set", "tea", "priceCents()", at=BUNDLE_SUM_LINE),
            MessageSpec("tea", "tea-set", "600", kind="return"),
            MessageSpec(
                "tea-set",
                "kit",
                "3000",
                kind="return",
                note="the bundle's own sum",
            ),
            MessageSpec("kit", "main", "3800", kind="return"),
        ),
        fragments=(
            Fragment(kind="loop", label="each item in the kit", first=1, last=8),
            Fragment(kind="loop", label="each item in the tea set", first=4, last=7),
        ),
    ),
    expected_output="Mug: 800\nTea set: 3000\nStarter kit: 3800\n",
    reference_url="https://refactoring.guru/design-patterns/composite",
    example_url="https://refactoring.guru/design-patterns/composite/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Composite, from p. 163 - the original "
        "formulation, including the transparency-versus-safety trade-off for child "
        "management.",
    ],
)
