"""The Flyweight pattern, refactored into place one step at a time.

Content is cross-checked against https://refactoring.guru/design-patterns/flyweight
and grounded in the Gang of Four's original formulation. The example domain
(an order history whose thousands of line items share a few product types) is
this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Related, Reveal, StepRole

LINE_ITEM_PROBLEM = """\
public class LineItem {

    private final String name;
    private final byte[] thumbnail;
    private final int quantity;

    public LineItem(String name, int quantity) {
        this.name = name;
        // Every line item loads its own copy of the same 4 KB
        // image, though thousands show the same few products.
        this.thumbnail = new byte[4096];
        this.quantity = quantity;
    }
}
"""

PRODUCT_TYPE = """\
public final class ProductType {

    // Intrinsic state: shared by every line item for this
    // product, so it must never change.
    private final String name;
    private final byte[] thumbnail;

    ProductType(String name) {
        this.name = name;
        this.thumbnail = new byte[4096];
    }

    // Extrinsic state is passed in, never stored.
    public String render(int quantity) {
        return quantity + " x " + name;
    }
}
"""

LINE_ITEM = """\
public class LineItem {

    // Extrinsic state, unique to this item, plus a reference
    // to the shared intrinsic part.
    private final ProductType type;
    private final int quantity;

    public LineItem(ProductType type, int quantity) {
        this.type = type;
        this.quantity = quantity;
    }

    public String render() {
        return type.render(quantity);
    }
}
"""

PRODUCT_TYPES = """\
import java.util.HashMap;
import java.util.Map;

public class ProductTypes {

    private final Map<String, ProductType> cache =
        new HashMap<>();

    // Hands out the shared flyweight, creating it only once.
    public ProductType of(String name) {
        ProductType type = cache.get(name);
        if (type == null) {
            type = new ProductType(name);
            cache.put(name, type);
        }
        return type;
    }

    public int created() {
        return cache.size();
    }
}
"""

PRODUCT_TYPE_WITH_STATIC_FACTORY = """\
import java.util.HashMap;
import java.util.Map;

public final class ProductType {

    private static final Map<String, ProductType> CACHE =
        new HashMap<>();

    private final String name;
    private final byte[] thumbnail;

    private ProductType(String name) {
        this.name = name;
        this.thumbnail = new byte[4096];
    }

    // The factory as a static method on the flyweight itself.
    public static ProductType of(String name) {
        ProductType type = CACHE.get(name);
        if (type == null) {
            type = new ProductType(name);
            CACHE.put(name, type);
        }
        return type;
    }

    public String render(int quantity) {
        return quantity + " x " + name;
    }
}
"""

ORDER_HISTORY = """\
import java.util.ArrayList;
import java.util.List;

public class OrderHistory {

    public static void main(String[] args) {
        ProductTypes types = new ProductTypes();
        String[] names = {"Mug", "Teapot", "Green tea"};
        List<LineItem> items = new ArrayList<>();
        for (int i = 0; i < 10_000; i++) {
            ProductType type = types.of(names[i % names.length]);
            items.add(new LineItem(type, 1 + i % 3));
        }
        System.out.println(items.get(3).render());
        System.out.println("line items: " + items.size());
        int created = types.created();
        System.out.println("product types created: " + created);
    }
}
"""

LOOKUP_LINE = ("OrderHistory.java", "ProductType type = types.of(names[i % names.length]);")

FLYWEIGHT = build_pattern(
    id="flyweight",
    name="Flyweight",
    category=Category.STRUCTURAL,
    intent=(
        "Fit huge numbers of similar objects into memory by sharing the state they have "
        "in common instead of copying it into each one."
    ),
    when_to_use=[
        "The program creates enormous numbers of similar objects, and they genuinely "
        "strain the memory available.",
        "Most of each object's state is the same across many objects and can be pulled "
        "out and shared.",
        "The state that differs can be passed in or recomputed when needed.",
    ],
    pitfalls=[
        "It is purely an optimisation. Without a measured memory problem, it only adds "
        "complexity.",
        "It can trade memory for CPU time when extrinsic state has to be recalculated.",
        "Shared flyweights must be immutable; one mutable field corrupts every object "
        "that shares it.",
    ],
    facts=[
        Fact(
            id="the-problem",
            text="Thousands of objects each holding a copy of identical heavy data "
            "waste memory.",
        ),
        Fact(
            id="optimisation-only",
            text="Flyweight is purely a memory optimisation; use it only when vast "
            "numbers of similar objects strain RAM.",
        ),
        Fact(
            id="intrinsic-extrinsic",
            text="Split state into intrinsic (shared, unchanging) and extrinsic (unique "
            "to each object).",
        ),
        Fact(
            id="immutable",
            text="Flyweights must be immutable, because many contexts share each one.",
        ),
        Fact(
            id="extrinsic-as-parameters",
            text="Flyweight methods receive the extrinsic state as parameters instead "
            "of storing it.",
        ),
        Fact(
            id="context",
            text="A context object pairs the extrinsic state with a reference to its "
            "shared flyweight.",
        ),
        Fact(
            id="factory-pool",
            text="A factory hands out an existing flyweight when one matches and "
            "creates one only on a miss.",
        ),
        Fact(
            id="cpu-tradeoff",
            text="It trades memory for CPU time and code complexity, especially when "
            "extrinsic state must be recomputed.",
        ),
        Fact(
            id="not-singleton",
            text="Unlike Singleton there are many flyweights, one per distinct intrinsic "
            "state, and they are immutable.",
        ),
    ],
    related=[
        Related(
            pattern_id="singleton",
            distinction="Singleton keeps one instance, which may be mutable; Flyweight "
            "keeps one immutable instance per distinct shared state.",
        ),
        Related(
            pattern_id="composite",
            distinction="The shared leaf nodes of a large Composite tree can be flyweights.",
        ),
        Related(
            pattern_id="facade",
            distinction="Flyweight makes many small objects cheap. Facade makes one "
            "object stand for a whole subsystem.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: identical data copied into every object",
            role=StepRole.PITFALL,
            explanation=(
                "An order history can hold tens of thousands of line items, and each "
                "one loads its own 4 KB product image, even though they show the same "
                "few products. That is a measurable memory problem, and the only reason "
                "to reach for this pattern."
            ),
            files={"LineItem.java": LINE_ITEM_PROBLEM},
            teaches=("the-problem", "optimisation-only"),
        ),
        StepSpec(
            title="Split shared state from unique state",
            role=StepRole.PROTECTION,
            explanation=(
                "The product's name and image are the same for every line item of that "
                "product, so they move into ProductType, whose fields are final: many "
                "items will share it, so it must never change. The quantity stays in "
                "the line item, and is passed to the flyweight when it is needed."
            ),
            files={"ProductType.java": PRODUCT_TYPE, "LineItem.java": LINE_ITEM},
            teaches=("intrinsic-extrinsic", "immutable", "context", "extrinsic-as-parameters"),
        ),
        StepSpec(
            title="Share flyweights through a factory",
            role=StepRole.CREATION,
            explanation=(
                "Splitting the state saves nothing if every item still makes its own "
                "ProductType. A factory keeps one per product name and hands the same "
                "object to everyone who asks. The walkthrough continues with a separate "
                "factory class."
            ),
            options=(
                OptionSpec(
                    key="factory-class",
                    title="A factory class",
                    explanation=(
                        "ProductTypes owns the pool. Clients ask it for a type by name, "
                        "and it creates one only on the first request."
                    ),
                    files={"ProductTypes.java": PRODUCT_TYPES},
                    recommended=True,
                ),
                OptionSpec(
                    key="static-factory",
                    title="A static method on the flyweight",
                    explanation=(
                        "The pool can live inside the flyweight class as a static map, "
                        "with a private constructor. Less code, but a global cache that "
                        "is harder to reset or test."
                    ),
                    files={"ProductType.java": PRODUCT_TYPE_WITH_STATIC_FACTORY},
                ),
            ),
            teaches=("factory-pool",),
        ),
        StepSpec(
            title="Create many contexts, few flyweights",
            role=StepRole.CLIENT,
            explanation=(
                "main builds ten thousand line items for three products. The program "
                "prints how many ProductTypes were actually created: three."
            ),
            files={"OrderHistory.java": ORDER_HISTORY},
            teaches=("context", "factory-pool"),
        ),
        StepSpec(
            title="Run it: the first request creates",
            role=StepRole.CLIENT,
            explanation=(
                "The first time anyone asks for a Mug, the factory finds nothing in its "
                "pool, creates the flyweight, and keeps it."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("factory-pool",),
        ),
        StepSpec(
            title="Run it: later requests share",
            role=StepRole.CLIENT,
            explanation=(
                "Every later Mug gets the very same object back, and nothing is created. "
                "When a line item renders, it passes its own quantity, the extrinsic "
                "state, to the shared flyweight."
            ),
            reveal=Reveal.TRACE,
            trace_upto=7,
            teaches=("extrinsic-as-parameters", "context"),
        ),
        StepSpec(
            title="Know it is only an optimisation",
            role=StepRole.PITFALL,
            explanation=(
                "Flyweight buys memory with complexity, and sometimes with CPU time when "
                "extrinsic state has to be recomputed. Measure first. And do not mistake "
                "it for Singleton: there is one shared, immutable object per distinct "
                "product, not one in total."
            ),
            teaches=("cpu-tradeoff", "not-singleton", "optimisation-only"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="OrderHistory"),
            Actor(id="types", label="types : ProductTypes", type_name="ProductTypes"),
            Actor(id="mug", label="mug : ProductType", type_name="ProductType"),
            Actor(id="item", label="item : LineItem", type_name="LineItem"),
        ),
        messages=(
            MessageSpec("main", "types", 'of("Mug")', note="item 0", at=LOOKUP_LINE),
            MessageSpec(
                "types",
                "mug",
                'new ProductType("Mug")',
                kind="create",
                at=("ProductTypes.java", "type = new ProductType(name);"),
            ),
            MessageSpec("types", "main", "mug", kind="return"),
            MessageSpec("main", "types", 'of("Mug")', note="item 3", at=LOOKUP_LINE),
            MessageSpec(
                "types",
                "main",
                "the same mug",
                kind="return",
                note="a hit: nothing created",
            ),
            MessageSpec(
                "main",
                "item",
                "render()",
                at=("OrderHistory.java", "System.out.println(items.get(3).render());"),
            ),
            MessageSpec(
                "item",
                "mug",
                "render(1)",
                note="the quantity is passed in",
                at=("LineItem.java", "return type.render(quantity);"),
            ),
        ),
        fragments=(Fragment(kind="opt", label="not in the pool yet", first=1, last=1),),
    ),
    expected_output="1 x Mug\nline items: 10000\nproduct types created: 3\n",
    reference_url="https://refactoring.guru/design-patterns/flyweight",
    example_url="https://refactoring.guru/design-patterns/flyweight/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Flyweight, from p. 195 - the original "
        "formulation of intrinsic and extrinsic state.",
    ],
)
