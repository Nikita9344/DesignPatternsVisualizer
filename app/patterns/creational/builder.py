"""The Builder pattern, built up one step at a time in Java.

Content is cross-checked against https://refactoring.guru/design-patterns/builder
and grounded in the Gang of Four's original formulation, with *Effective Java*
item 2 for the fluent builder Java developers meet day to day. The example
domain (an order and its receipt, built from one recipe) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------

ORDER = """\
import java.util.List;

public class Order {

    private final String customer;
    private final List<String> items;
    private final String shipping;
    private final boolean giftWrapped;
    private final String note;

    public Order(String customer, List<String> items) {
        this(customer, items, "standard", false, null);
    }

    public Order(String customer, List<String> items,
            String shipping, boolean giftWrapped, String note) {
        this.customer = customer;
        this.items = List.copyOf(items);
        this.shipping = shipping;
        this.giftWrapped = giftWrapped;
        this.note = note;
    }

    public String summary() {
        String wrap = giftWrapped ? ", gift wrapped" : "";
        String extra = note == null ? "" : " (" + note + ")";
        return customer + ": " + String.join(", ", items)
            + " via " + shipping + wrap + extra;
    }
}
"""

RECEIPT = """\
public class Receipt {

    private final String text;

    public Receipt(String text) {
        this.text = text;
    }

    public String text() {
        return text;
    }
}
"""

# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

ORDER_BUILDER = """\
public interface OrderBuilder {

    void reset();

    void customer(String id);

    void addItem(String sku);

    void shipping(String method);

    void giftNote(String note);
}
"""

PLACED_ORDER_BUILDER = """\
import java.util.ArrayList;
import java.util.List;

public class PlacedOrderBuilder implements OrderBuilder {

    private String customer;
    private List<String> items = new ArrayList<>();
    private String shipping = "standard";
    private String note;

    @Override
    public void reset() {
        customer = null;
        items = new ArrayList<>();
        shipping = "standard";
        note = null;
    }

    @Override
    public void customer(String id) {
        customer = id;
    }

    @Override
    public void addItem(String sku) {
        items.add(sku);
    }

    @Override
    public void shipping(String method) {
        shipping = method;
    }

    @Override
    public void giftNote(String note) {
        this.note = note;
    }

    // Not in the interface: each builder returns its own
    // product type. Handing it over also resets the builder.
    public Order getResult() {
        Order order = new Order(customer, items, shipping,
            note != null, note);
        reset();
        return order;
    }
}
"""

RECEIPT_BUILDER = r"""public class ReceiptBuilder implements OrderBuilder {

    private StringBuilder lines = new StringBuilder();

    @Override
    public void reset() {
        lines = new StringBuilder();
    }

    @Override
    public void customer(String id) {
        lines.append("Receipt for ").append(id).append('\n');
    }

    @Override
    public void addItem(String sku) {
        lines.append("  1 x ").append(sku).append('\n');
    }

    @Override
    public void shipping(String method) {
        lines.append("  shipping: ").append(method)
            .append('\n');
    }

    @Override
    public void giftNote(String note) {
        lines.append("  gift note: ").append(note).append('\n');
    }

    public Receipt getResult() {
        Receipt receipt = new Receipt(lines.toString());
        reset();
        return receipt;
    }
}
"""

DIRECTOR = """\
public class CheckoutDirector {

    // A reusable recipe. It knows the order of the steps,
    // never which builder it is driving.
    public void giftOrder(OrderBuilder builder, String customer) {
        builder.reset();
        builder.customer(customer);
        builder.addItem("mug");
        builder.addItem("tea");
        builder.shipping("express");
        builder.giftNote("Happy birthday!");
    }
}
"""

# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

CHECKOUT_PROBLEM = """\
import java.util.List;

public class Checkout {

    Order giftOrder() {
        // Which argument is which? What does true mean? Every
        // new option means another constructor overload.
        return new Order("c-42", List.of("mug", "tea"),
            "express", true, "Happy birthday!");
    }
}
"""

CHECKOUT_WITH_DIRECTOR = """\
public class Checkout {

    private final CheckoutDirector director =
        new CheckoutDirector();

    Order giftOrder(String customer) {
        PlacedOrderBuilder builder = new PlacedOrderBuilder();
        director.giftOrder(builder, customer);
        return builder.getResult();
    }
}
"""

CHECKOUT_DRIVES_BUILDER = """\
public class Checkout {

    Order giftOrder(String customer) {
        PlacedOrderBuilder builder = new PlacedOrderBuilder();
        builder.customer(customer);
        builder.addItem("mug");
        builder.addItem("tea");
        builder.shipping("express");
        builder.giftNote("Happy birthday!");
        return builder.getResult();
    }
}
"""

CHECKOUT = """\
public class Checkout {

    private final CheckoutDirector director =
        new CheckoutDirector();

    public static void main(String[] args) {
        Checkout checkout = new Checkout();
        System.out.println(checkout.giftOrder("c-42").summary());
        System.out.print(checkout.giftReceipt("c-42").text());
    }

    Order giftOrder(String customer) {
        PlacedOrderBuilder builder = new PlacedOrderBuilder();
        director.giftOrder(builder, customer);
        return builder.getResult();
    }

    Receipt giftReceipt(String customer) {
        ReceiptBuilder receiptBuilder = new ReceiptBuilder();
        director.giftOrder(receiptBuilder, customer);
        return receiptBuilder.getResult();
    }
}
"""

BUILDER = build_pattern(
    id="builder",
    name="Builder",
    category=Category.CREATIONAL,
    intent=(
        "Construct a complex object step by step, so the same construction process can "
        "produce different representations."
    ),
    when_to_use=[
        "An object has many optional parts or settings, and its constructor overloads "
        "are getting out of hand.",
        "The same construction process should produce different representations: an "
        "order and its receipt from one recipe.",
        "You build composite structures step by step, even recursively, with some steps "
        "deferred, and the product should stay out of reach until it is complete.",
    ],
    pitfalls=[
        "More classes: one builder per representation, plus an optional director.",
        "A builder holds state between calls. It is not meant to be shared between "
        "threads, or reused without a reset.",
        "If an object has only a few required fields, a plain constructor or a static "
        "factory is simpler.",
    ],
    lanes=[
        Lane(id="products", title="Products"),
        Lane(id="builders", title="Builders"),
        Lane(id="client", title="Director & client"),
    ],
    type_lanes={
        "Order": "products",
        "Receipt": "products",
        "OrderBuilder": "builders",
        "PlacedOrderBuilder": "builders",
        "ReceiptBuilder": "builders",
        "CheckoutDirector": "client",
        "Checkout": "client",
    },
    facts=[
        Fact(
            id="telescoping",
            text="Constructors with many optional parameters grow into telescoping "
            "overloads and calls full of nulls and booleans.",
        ),
        Fact(
            id="step-interface",
            text="The builder interface declares the construction steps every "
            "representation shares.",
        ),
        Fact(
            id="concrete-builders",
            text="Each concrete builder carries out the same steps its own way and "
            "assembles its own product.",
        ),
        Fact(
            id="products-unrelated",
            text="Products need not share a type, so the result is fetched from the "
            "concrete builder, not through the interface. (If every product comes from "
            "one hierarchy, the interface can declare the fetch method.)",
        ),
        Fact(
            id="hidden-until-done",
            text="The product is not available while it is being built; you take it "
            "once the steps are done.",
        ),
        Fact(
            id="reset-after-fetch",
            text="After handing over its product, a builder is typically reset, ready "
            "for the next one.",
        ),
        Fact(
            id="director-optional",
            text="A director stores reusable recipes (sequences of steps). It is "
            "optional: the client can drive a builder itself.",
        ),
        Fact(
            id="same-recipe",
            text="One recipe run against different builders yields different products.",
        ),
        Fact(
            id="vs-abstract-factory",
            text="Abstract Factory hands a product back immediately. Builder lets you "
            "run steps before you take it.",
        ),
        Fact(
            id="fluent-builder",
            text="Java's everyday fluent builder (Effective Java, item 2) tackles "
            "telescoping constructors; the Gang of Four's Builder also separates "
            "construction from representation.",
        ),
    ],
    related=[
        Related(
            pattern_id="abstract-factory",
            distinction="Abstract Factory returns each product at once. Builder "
            "assembles one product over several steps.",
        ),
        Related(
            pattern_id="composite",
            distinction="Builders suit Composite trees well, because construction steps "
            "can call themselves recursively.",
        ),
        Related(
            pattern_id="factory-method",
            distinction="Designs often start with Factory Method and evolve into Builder "
            "once construction gets complicated.",
        ),
        Related(
            pattern_id="bridge",
            distinction="A director can play the abstraction and the builders the "
            "implementations, so the two vary independently.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: a telescoping constructor",
            role=StepRole.PITFALL,
            lane="client",
            explanation=(
                "Order takes five constructor arguments, three of them optional, so it "
                "grows overloads, and callers pass strings, booleans and nulls in an "
                "order nobody can read. Every new option makes it worse."
            ),
            files={"Order.java": ORDER, "Checkout.java": CHECKOUT_PROBLEM},
            teaches=("telescoping",),
        ),
        StepSpec(
            title="Declare the construction steps",
            role=StepRole.DECLARATION,
            lane="builders",
            explanation=(
                "Name each step once, in an interface: who the customer is, what is in "
                "the order, how it ships, whether it is a gift. Every way of building "
                "an order will offer these same steps."
            ),
            files={"OrderBuilder.java": ORDER_BUILDER},
            teaches=("step-interface",),
        ),
        StepSpec(
            title="Build the order step by step",
            role=StepRole.IMPLEMENTATION,
            lane="builders",
            explanation=(
                "PlacedOrderBuilder collects each step's input, and only getResult() "
                "turns it into an Order, so nobody can use a half-built order. Handing "
                "the order over resets the builder for the next one."
            ),
            files={"PlacedOrderBuilder.java": PLACED_ORDER_BUILDER},
            teaches=("concrete-builders", "hidden-until-done", "reset-after-fetch"),
        ),
        StepSpec(
            title="Same steps, a different product",
            role=StepRole.IMPLEMENTATION,
            lane="builders",
            explanation=(
                "ReceiptBuilder implements the very same steps but produces a Receipt, "
                "which has nothing in common with Order. That is why getResult() is not "
                "in the interface: each builder returns its own type."
            ),
            files={"Receipt.java": RECEIPT, "ReceiptBuilder.java": RECEIPT_BUILDER},
            teaches=("products-unrelated", "concrete-builders"),
        ),
        StepSpec(
            title="Decide who runs the steps",
            role=StepRole.ACCESS,
            lane="client",
            explanation=(
                "The order of the steps is itself knowledge worth reusing. A director "
                "keeps that recipe in one place; without one, every caller repeats it. "
                "The walkthrough continues with the director."
            ),
            options=(
                OptionSpec(
                    key="director",
                    title="A director runs the recipe",
                    explanation=(
                        "CheckoutDirector knows the steps of a gift order and drives any "
                        "OrderBuilder through them. Checkout only picks the builder and "
                        "collects the result."
                    ),
                    files={
                        "CheckoutDirector.java": DIRECTOR,
                        "Checkout.java": CHECKOUT_WITH_DIRECTOR,
                    },
                    recommended=True,
                ),
                OptionSpec(
                    key="client-driven",
                    title="The client drives the builder",
                    explanation=(
                        "The director is optional. Checkout can call the steps itself, "
                        "which is fine for a single use, but the recipe now lives in the "
                        "caller and gets copied wherever it is needed."
                    ),
                    files={"Checkout.java": CHECKOUT_DRIVES_BUILDER},
                ),
            ),
            teaches=("director-optional",),
        ),
        StepSpec(
            title="One recipe, two products",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Checkout runs the same gift-order recipe twice: once into a "
                "PlacedOrderBuilder for the order, once into a ReceiptBuilder for the "
                "receipt. Nothing in the recipe changed."
            ),
            files={"Checkout.java": CHECKOUT},
            teaches=("same-recipe",),
        ),
        StepSpec(
            title="Run it: the director drives the steps",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "The director calls each step in order on a builder it knows only as an "
                "OrderBuilder. No Order exists yet; the builder is only collecting."
            ),
            reveal=Reveal.TRACE,
            trace_upto=8,
            teaches=("director-optional", "hidden-until-done"),
        ),
        StepSpec(
            title="Run it: the client takes the result",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Checkout asks its own builder for the result. Only now is the Order "
                "constructed, and the builder resets itself, ready for the next order."
            ),
            reveal=Reveal.TRACE,
            trace_upto=12,
            teaches=("hidden-until-done", "reset-after-fetch"),
        ),
        StepSpec(
            title="Know where it fits",
            role=StepRole.PITFALL,
            lane="builders",
            explanation=(
                "Builder earns its classes when construction has steps worth naming or "
                "more than one representation. Most Java code meets a lighter cousin: "
                "the fluent static nested Builder from Effective Java, aimed squarely "
                "at telescoping constructors."
            ),
            teaches=("vs-abstract-factory", "fluent-builder"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="checkout", label="checkout : Checkout", type_name="Checkout"),
            Actor(
                id="director",
                label="director : CheckoutDirector",
                type_name="CheckoutDirector",
            ),
            Actor(
                id="builder",
                label="builder : PlacedOrderBuilder",
                type_name="PlacedOrderBuilder",
            ),
            Actor(id="order", label="order : Order", type_name="Order"),
        ),
        messages=(
            MessageSpec(
                "checkout",
                "builder",
                "new PlacedOrderBuilder()",
                kind="create",
                at=("Checkout.java", "PlacedOrderBuilder builder = new PlacedOrderBuilder();"),
            ),
            MessageSpec(
                "checkout",
                "director",
                "giftOrder(builder, customer)",
                at=("Checkout.java", "director.giftOrder(builder, customer);"),
            ),
            MessageSpec(
                "director",
                "builder",
                "reset()",
                at=("CheckoutDirector.java", "builder.reset();"),
            ),
            MessageSpec(
                "director",
                "builder",
                'customer("c-42")',
                at=("CheckoutDirector.java", "builder.customer(customer);"),
            ),
            MessageSpec(
                "director",
                "builder",
                'addItem("mug")',
                at=("CheckoutDirector.java", 'builder.addItem("mug");'),
            ),
            MessageSpec(
                "director",
                "builder",
                'addItem("tea")',
                at=("CheckoutDirector.java", 'builder.addItem("tea");'),
            ),
            MessageSpec(
                "director",
                "builder",
                'shipping("express")',
                at=("CheckoutDirector.java", 'builder.shipping("express");'),
            ),
            MessageSpec(
                "director",
                "builder",
                "giftNote(note)",
                at=("CheckoutDirector.java", 'builder.giftNote("Happy birthday!");'),
            ),
            MessageSpec(
                "checkout",
                "builder",
                "getResult()",
                at=("Checkout.java", "return builder.getResult();"),
            ),
            MessageSpec(
                "builder",
                "order",
                "new Order(...)",
                kind="create",
                note="the product exists only from here",
                at=(
                    "PlacedOrderBuilder.java",
                    "Order order = new Order(customer, items, shipping,",
                ),
            ),
            MessageSpec(
                "builder",
                "builder",
                "reset()",
                kind="self",
                note="ready for the next order",
                at=("PlacedOrderBuilder.java", "        reset();"),
            ),
            MessageSpec("builder", "checkout", "order", kind="return"),
        ),
    ),
    expected_output=(
        "c-42: mug, tea via express, gift wrapped (Happy birthday!)\n"
        "Receipt for c-42\n"
        "  1 x mug\n"
        "  1 x tea\n"
        "  shipping: express\n"
        "  gift note: Happy birthday!\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/builder",
    example_url="https://refactoring.guru/design-patterns/builder/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Builder, pp. 97-106 - the original "
        "formulation, with the director and multiple representations.",
        "Bloch, Effective Java, 3rd ed. (2018), Item 2 - consider a builder when faced "
        "with many constructor parameters: the fluent builder idiom.",
    ],
)
