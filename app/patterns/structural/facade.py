"""The Facade pattern, refactored into place one step at a time.

Content is cross-checked against https://refactoring.guru/design-patterns/facade
and grounded in the Gang of Four's original formulation. The example domain (a
checkout facade over inventory, payments and shipping) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Lane, Related, Reveal, StepRole

INVENTORY = """\
public class Inventory {

    public boolean reserve(String sku) {
        System.out.println("inventory: reserved " + sku);
        return true;
    }
}
"""

PAYMENTS = """\
public class Payments {

    public String charge(String card, long cents) {
        System.out.println("payments: charged " + cents);
        return "pay-1";
    }
}
"""

SHIPPING = """\
public class Shipping {

    public String book(String sku, String address) {
        System.out.println("shipping: booked " + sku);
        return "ship-1";
    }
}
"""

CONTROLLER_PROBLEM = """\
public class OrderController {

    private final Inventory inventory = new Inventory();
    private final Payments payments = new Payments();
    private final Shipping shipping = new Shipping();

    // The controller knows every subsystem and the exact
    // choreography; so does every other caller that orders.
    public void placeOrder(String sku, String card, String to) {
        if (!inventory.reserve(sku)) {
            return;
        }
        payments.charge(card, 2500);
        shipping.book(sku, to);
    }
}
"""

CHECKOUT_FACADE = """\
public class CheckoutFacade {

    private final Inventory inventory = new Inventory();
    private final Payments payments = new Payments();
    private final Shipping shipping = new Shipping();

    // One simple entry point over the whole subsystem. It adds
    // no behaviour of its own; it sequences existing calls.
    public String placeOrder(String sku, String card, String to) {
        if (!inventory.reserve(sku)) {
            return "out of stock";
        }
        payments.charge(card, 2500);
        shipping.book(sku, to);
        return "confirmed";
    }
}
"""

CONTROLLER = """\
public class OrderController {

    private final CheckoutFacade checkout = new CheckoutFacade();

    // One call; no idea which subsystems are behind it.
    public void placeOrder(String sku, String card, String to) {
        System.out.println(checkout.placeOrder(sku, card, to));
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        new OrderController().placeOrder("mug", "4242", "N1 9GU");
    }
}
"""

FACADE = build_pattern(
    id="facade",
    name="Facade",
    category=Category.STRUCTURAL,
    intent=(
        "Give a complex subsystem one simple entry point that covers what most clients "
        "actually need."
    ),
    when_to_use=[
        "Clients need a small, common slice of a large or fiddly subsystem.",
        "Several callers repeat the same choreography across the same set of classes.",
        "You want to layer a system, with each layer reached through one entry point.",
    ],
    pitfalls=[
        "A facade can grow into a god object coupled to everything. Split it into "
        "several focused facades when it does.",
        "It may offer less than the subsystem does; clients that need more should still "
        "be able to reach the subsystem directly.",
        "It adds no behaviour. Business rules creeping into it make it something else.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="facade", title="Facade"),
        Lane(id="subsystem", title="Subsystem"),
    ],
    type_lanes={
        "OrderController": "client",
        "Shop": "client",
        "CheckoutFacade": "facade",
        "Inventory": "subsystem",
        "Payments": "subsystem",
        "Shipping": "subsystem",
    },
    facts=[
        Fact(
            id="the-problem",
            text="Clients that orchestrate a subsystem themselves are coupled to every "
            "class in it and repeat the choreography.",
        ),
        Fact(
            id="simple-entry-point",
            text="A facade offers a simple interface to the part of a subsystem a client "
            "actually needs, and usually sets the subsystem up and manages its lifecycle "
            "itself.",
        ),
        Fact(
            id="sequences-only",
            text="A facade adds no new functionality; it only sequences calls the "
            "subsystem already offers.",
        ),
        Fact(
            id="subsystem-unaware",
            text="Subsystem classes do not know the facade exists, and stay usable directly.",
        ),
        Fact(
            id="isolates-change",
            text="Changes inside the subsystem stop at the facade, as long as clients go "
            "through it, so those clients do not change.",
        ),
        Fact(
            id="god-object",
            text="A facade can become a god object coupled to everything; split it into "
            "more facades when it does.",
        ),
        Fact(
            id="vs-mediator",
            text="A mediator sits between components that know it; behind a facade, "
            "subsystem objects still talk to each other directly.",
        ),
        Fact(
            id="vs-adapter",
            text="Adapter makes one existing interface usable. A facade defines a new, "
            "simpler interface over many objects.",
        ),
    ],
    related=[
        Related(
            pattern_id="adapter",
            distinction="Adapter wraps one object to change its interface. A facade "
            "fronts a whole subsystem with a new, simpler one.",
        ),
        Related(
            pattern_id="mediator",
            distinction="Mediator routes communication between components that know "
            "it. A facade's subsystem is unaware of it.",
        ),
        Related(
            pattern_id="singleton",
            distinction="One facade per subsystem is usually enough, so facades are "
            "often singletons.",
        ),
        Related(
            pattern_id="abstract-factory",
            distinction="If all you want to hide is how subsystem objects are created, "
            "an abstract factory is the lighter tool.",
        ),
        Related(
            pattern_id="flyweight",
            distinction="Flyweight shows how to make many small objects cheap; a facade "
            "makes one object stand for a whole subsystem.",
        ),
        Related(
            pattern_id="proxy",
            distinction="Both front a complex entity and set it up themselves, but a "
            "proxy has the same interface as its service, so the two are "
            "interchangeable.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: every caller knows the whole subsystem",
            role=StepRole.PITFALL,
            lane="client",
            explanation=(
                "To place an order, the controller reserves stock, takes payment and "
                "books shipping, in the right order. It is coupled to all three classes, "
                "and every other place that places orders repeats the same steps."
            ),
            files={
                "Inventory.java": INVENTORY,
                "Payments.java": PAYMENTS,
                "Shipping.java": SHIPPING,
                "OrderController.java": CONTROLLER_PROBLEM,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Put one entry point in front",
            role=StepRole.ACCESS,
            lane="facade",
            explanation=(
                "CheckoutFacade owns the choreography and offers a single placeOrder(). "
                "It adds nothing new: it calls the same three classes in the same "
                "order. The subsystem classes are untouched and have no idea it exists."
            ),
            files={"CheckoutFacade.java": CHECKOUT_FACADE},
            teaches=("simple-entry-point", "sequences-only", "subsystem-unaware"),
        ),
        StepSpec(
            title="Talk only to the facade",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "The controller now holds one CheckoutFacade instead of three subsystem "
                "objects. If shipping changes how it books parcels, only the facade "
                "changes."
            ),
            files={"OrderController.java": CONTROLLER, "Shop.java": SHOP},
            teaches=("isolates-change", "simple-entry-point"),
        ),
        StepSpec(
            title="Run it: the facade sequences the subsystem",
            role=StepRole.CLIENT,
            lane="facade",
            explanation=(
                "One call from the controller becomes three calls inside, made only if "
                "stock was reserved. The controller sees just the final answer."
            ),
            reveal=Reveal.TRACE,
            trace_upto=5,
            teaches=("sequences-only",),
        ),
        StepSpec(
            title="Keep it thin",
            role=StepRole.PITFALL,
            lane="facade",
            explanation=(
                "A convenient facade attracts more and more methods until it is coupled "
                "to everything. Split it by purpose before that happens. It is not a "
                "mediator: the subsystem never calls back into it. And it is not an "
                "adapter: it invents a simpler interface rather than translating one."
            ),
            teaches=("god-object", "vs-mediator", "vs-adapter", "subsystem-unaware"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(
                id="controller",
                label="controller : OrderController",
                type_name="OrderController",
            ),
            Actor(id="facade", label="checkout : CheckoutFacade", type_name="CheckoutFacade"),
            Actor(id="inventory", label="inventory : Inventory", type_name="Inventory"),
            Actor(id="payments", label="payments : Payments", type_name="Payments"),
            Actor(id="shipping", label="shipping : Shipping", type_name="Shipping"),
        ),
        messages=(
            MessageSpec(
                "controller",
                "facade",
                "placeOrder(sku, card, to)",
                at=("OrderController.java", "checkout.placeOrder(sku, card, to)"),
            ),
            MessageSpec(
                "facade",
                "inventory",
                "reserve(sku)",
                at=("CheckoutFacade.java", "inventory.reserve(sku)"),
            ),
            MessageSpec(
                "facade",
                "payments",
                "charge(card, 2500)",
                at=("CheckoutFacade.java", "payments.charge(card, 2500);"),
            ),
            MessageSpec(
                "facade",
                "shipping",
                "book(sku, to)",
                at=("CheckoutFacade.java", "shipping.book(sku, to);"),
            ),
            MessageSpec("facade", "controller", '"confirmed"', kind="return"),
        ),
        fragments=(Fragment(kind="opt", label="stock reserved", first=2, last=3),),
    ),
    expected_output=(
        "inventory: reserved mug\npayments: charged 2500\nshipping: booked mug\nconfirmed\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/facade",
    example_url="https://refactoring.guru/design-patterns/facade/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Facade, from p. 185 - the original "
        "formulation, including layering subsystems behind facades.",
    ],
)
