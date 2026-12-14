"""The Abstract Factory pattern, refactored into place one step at a time.

Content is cross-checked against
https://refactoring.guru/design-patterns/abstract-factory and grounded in the
Gang of Four's original formulation. The example domain (shipping carriers,
each with a matching label and tracker) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

# ---------------------------------------------------------------------------
# Products: labels and trackers, in two carrier families
# ---------------------------------------------------------------------------

COURIER_LABEL_CONCRETE = """\
public class CourierLabel {

    private final String orderId;

    public CourierLabel(String orderId) {
        this.orderId = orderId;
    }

    public String print() {
        return "[courier label] " + orderId;
    }
}
"""

POSTAL_LABEL_CONCRETE = """\
public class PostalLabel {

    private final String orderId;

    public PostalLabel(String orderId) {
        this.orderId = orderId;
    }

    public String print() {
        return "[postal label] " + orderId;
    }
}
"""

COURIER_TRACKER_CONCRETE = """\
public class CourierTracker {

    public String status(String orderId) {
        return "courier: " + orderId + " out for delivery";
    }
}
"""

POSTAL_TRACKER_CONCRETE = """\
public class PostalTracker {

    public String status(String orderId) {
        return "postal: " + orderId + " at the sorting office";
    }
}
"""

SHIPPING_LABEL = """\
public interface ShippingLabel {

    String print();
}
"""

TRACKER = """\
public interface Tracker {

    String status(String orderId);
}
"""

COURIER_LABEL = """\
public class CourierLabel implements ShippingLabel {

    private final String orderId;

    public CourierLabel(String orderId) {
        this.orderId = orderId;
    }

    @Override
    public String print() {
        return "[courier label] " + orderId;
    }
}
"""

POSTAL_LABEL = """\
public class PostalLabel implements ShippingLabel {

    private final String orderId;

    public PostalLabel(String orderId) {
        this.orderId = orderId;
    }

    @Override
    public String print() {
        return "[postal label] " + orderId;
    }
}
"""

COURIER_TRACKER = """\
public class CourierTracker implements Tracker {

    @Override
    public String status(String orderId) {
        return "courier: " + orderId + " out for delivery";
    }
}
"""

POSTAL_TRACKER = """\
public class PostalTracker implements Tracker {

    @Override
    public String status(String orderId) {
        return "postal: " + orderId + " at the sorting office";
    }
}
"""

# ---------------------------------------------------------------------------
# Factories
# ---------------------------------------------------------------------------

CARRIER_FACTORY = """\
public interface CarrierFactory {

    ShippingLabel createLabel(String orderId);

    Tracker createTracker();
}
"""

COURIER_FACTORY = """\
public class CourierFactory implements CarrierFactory {

    @Override
    public ShippingLabel createLabel(String orderId) {
        return new CourierLabel(orderId);
    }

    @Override
    public Tracker createTracker() {
        return new CourierTracker();
    }
}
"""

POSTAL_FACTORY = """\
public class PostalFactory implements CarrierFactory {

    @Override
    public ShippingLabel createLabel(String orderId) {
        return new PostalLabel(orderId);
    }

    @Override
    public Tracker createTracker() {
        return new PostalTracker();
    }
}
"""

# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

FULFILMENT_PROBLEM = """\
public class Fulfilment {

    public void ship(String orderId, String carrier) {
        // Two separate choices that must agree. An unknown
        // carrier gets a postal label and a courier tracker.
        String label = carrier.equals("courier")
            ? new CourierLabel(orderId).print()
            : new PostalLabel(orderId).print();
        String status = carrier.equals("postal")
            ? new PostalTracker().status(orderId)
            : new CourierTracker().status(orderId);
        System.out.println(label + " | " + status);
    }
}
"""

FULFILMENT = """\
public class Fulfilment {

    private final CarrierFactory carrier;

    public Fulfilment(CarrierFactory carrier) {
        this.carrier = carrier;
    }

    public void ship(String orderId) {
        // Both products come from one factory, so they
        // always belong to the same carrier.
        ShippingLabel label = carrier.createLabel(orderId);
        Tracker tracker = carrier.createTracker();
        String status = tracker.status(orderId);
        System.out.println(label.print() + " | " + status);
    }
}
"""

SHOP = """\
public class Shop {

    // Read once from configuration. Everything after this
    // works with whichever carrier family was chosen.
    static CarrierFactory carrierFor(String setting) {
        if (setting.equals("courier")) {
            return new CourierFactory();
        }
        return new PostalFactory();
    }

    public static void main(String[] args) {
        Fulfilment postal = new Fulfilment(carrierFor("postal"));
        postal.ship("A-1001");
        new Fulfilment(carrierFor("courier")).ship("A-1002");
    }
}
"""

ABSTRACT_FACTORY = build_pattern(
    id="abstract-factory",
    name="Abstract Factory",
    category=Category.CREATIONAL,
    intent=(
        "Create whole families of related objects through one interface, so client "
        "code never names a concrete class and never mixes families."
    ),
    when_to_use=[
        "Your code works with several families of related objects, and mixing members "
        "of different families would be a bug.",
        "Which family to use is a configuration decision, and client code should never "
        "name a concrete class.",
        "New families will arrive more often than new kinds of product.",
        "A class has a set of factory methods that blur its main job: extract them into "
        "a stand-alone factory, or a full abstract factory.",
    ],
    pitfalls=[
        "Adding a new kind of product touches the abstract factory and every concrete "
        "factory. If product types change often, the pattern fights you.",
        "It introduces many interfaces and classes at once. With a single family it is "
        "pure overhead.",
        "The factory still has to be chosen and passed in somewhere. Keep that in one "
        "place, at the edge of the system.",
    ],
    lanes=[
        Lane(id="labels", title="Labels"),
        Lane(id="factories", title="Factories"),
        Lane(id="trackers", title="Trackers"),
        Lane(id="client", title="Client"),
    ],
    type_lanes={
        "ShippingLabel": "labels",
        "CourierLabel": "labels",
        "PostalLabel": "labels",
        "CarrierFactory": "factories",
        "CourierFactory": "factories",
        "PostalFactory": "factories",
        "Tracker": "trackers",
        "CourierTracker": "trackers",
        "PostalTracker": "trackers",
        "Fulfilment": "client",
        "Shop": "client",
    },
    facts=[
        Fact(
            id="the-problem",
            text="Choosing each product separately lets the choices drift apart: nothing "
            "stops a courier label going out with a postal tracker.",
        ),
        Fact(
            id="the-matrix",
            text="Think of a matrix: product types across, families down. Each concrete "
            "factory is one row of it.",
        ),
        Fact(
            id="product-interfaces",
            text="Every product type gets its own interface, which each family implements.",
        ),
        Fact(
            id="factory-interface",
            text="The abstract factory declares one creation method per product type, "
            "each returning that product's interface.",
        ),
        Fact(
            id="family-consistency",
            text="A concrete factory only creates products of its own family, so "
            "whatever it returns works together.",
        ),
        Fact(
            id="client-sees-interfaces",
            text="Client code holds the factory and the products only through "
            "interfaces, never a concrete class.",
        ),
        Fact(
            id="choose-once",
            text="The concrete factory is chosen once, when the application is "
            "configured; often a single shared instance.",
        ),
        Fact(
            id="add-family-easy",
            text="Adding a family is cheap: a new factory plus one class per product, "
            "with no change to client code.",
        ),
        Fact(
            id="add-product-hard",
            text="Adding a product type is expensive: the factory interface and every "
            "concrete factory must change.",
        ),
        Fact(
            id="made-of-factory-methods",
            text="Each creation method on an abstract factory is itself a factory method.",
        ),
    ],
    related=[
        Related(
            pattern_id="factory-method",
            distinction="An abstract factory is usually built from factory methods, one "
            "per product type.",
        ),
        Related(
            pattern_id="builder",
            distinction="Abstract Factory hands each product back immediately. Builder "
            "lets you run several steps before you take the result.",
        ),
        Related(
            pattern_id="prototype",
            distinction="A factory can clone stored prototypes instead of calling "
            "constructors, so families can be configured at runtime.",
        ),
        Related(
            pattern_id="singleton",
            distinction="A concrete factory is often a singleton: one per family is enough.",
        ),
        Related(
            pattern_id="facade",
            distinction="If all you need is to hide how a subsystem's objects are "
            "created, an abstract factory can do that job instead of a facade.",
        ),
        Related(
            pattern_id="bridge",
            distinction="When some abstractions can only work with specific "
            "implementations, an abstract factory can encapsulate those pairings and "
            "hide them from the client.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: choices that can disagree",
            role=StepRole.PITFALL,
            lane="client",
            explanation=(
                "Fulfilment picks a label and a tracker with two separate conditions. "
                "They look alike but are not: for a carrier it doesn't recognise, it "
                "prints a postal label and tracks with the courier. Every product that "
                "has to match its siblings is a chance for exactly this bug."
            ),
            files={
                "CourierLabel.java": COURIER_LABEL_CONCRETE,
                "PostalLabel.java": POSTAL_LABEL_CONCRETE,
                "CourierTracker.java": COURIER_TRACKER_CONCRETE,
                "PostalTracker.java": POSTAL_TRACKER_CONCRETE,
                "Fulfilment.java": FULFILMENT_PROBLEM,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Give each product type an interface",
            role=StepRole.DECLARATION,
            lane="labels",
            explanation=(
                "Two product types, labels and trackers, each get an interface that "
                "both carriers implement. The diagram is now a matrix: product types "
                "across, carrier families down, one row per carrier."
            ),
            files={
                "ShippingLabel.java": SHIPPING_LABEL,
                "Tracker.java": TRACKER,
                "CourierLabel.java": COURIER_LABEL,
                "PostalLabel.java": POSTAL_LABEL,
                "CourierTracker.java": COURIER_TRACKER,
                "PostalTracker.java": POSTAL_TRACKER,
            },
            teaches=("product-interfaces", "the-matrix"),
        ),
        StepSpec(
            title="Declare the abstract factory",
            role=StepRole.DECLARATION,
            lane="factories",
            explanation=(
                "One interface with one creation method per product type, each "
                "returning the product's interface. Each of those methods is a factory "
                "method; the abstract factory is the set of them that belongs together."
            ),
            files={"CarrierFactory.java": CARRIER_FACTORY},
            teaches=("factory-interface", "made-of-factory-methods"),
        ),
        StepSpec(
            title="One concrete factory per family",
            role=StepRole.IMPLEMENTATION,
            lane="factories",
            explanation=(
                "CourierFactory only ever makes courier products, PostalFactory only "
                "postal ones. Each factory is one row of the matrix, so the products it "
                "hands out are guaranteed to match."
            ),
            files={
                "CourierFactory.java": COURIER_FACTORY,
                "PostalFactory.java": POSTAL_FACTORY,
            },
            teaches=("family-consistency", "the-matrix"),
        ),
        StepSpec(
            title="Make the client depend on the factory",
            role=StepRole.CONNECTION,
            lane="client",
            explanation=(
                "Fulfilment now receives a CarrierFactory and asks it for both products. "
                "It names no concrete class at all, and it can no longer mix carriers: "
                "both products come from the same factory."
            ),
            files={"Fulfilment.java": FULFILMENT},
            teaches=("client-sees-interfaces", "family-consistency"),
        ),
        StepSpec(
            title="Choose the family once",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "The only code that knows about concrete factories runs once, from "
                "configuration. Everything downstream just receives a CarrierFactory."
            ),
            files={"Shop.java": SHOP},
            teaches=("choose-once",),
        ),
        StepSpec(
            title="Run it: the family is wired in",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "main asks for the postal family and hands the factory to Fulfilment. "
                "From here on, nothing mentions postal again."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("choose-once", "client-sees-interfaces"),
        ),
        StepSpec(
            title="Run it: one factory, matching products",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Fulfilment asks the same factory for a label and a tracker, and gets a "
                "postal pair. It never chose a carrier; it only had one factory to ask."
            ),
            reveal=Reveal.TRACE,
            trace_upto=9,
            teaches=("family-consistency",),
        ),
        StepSpec(
            title="Know the asymmetry",
            role=StepRole.PITFALL,
            lane="factories",
            explanation=(
                "Look at the matrix. A new carrier is a new row: one factory and one "
                "class per product, and no client changes. A new kind of product is a "
                "new column: the CarrierFactory interface and every factory must "
                "change. Use the pattern when rows grow faster than columns."
            ),
            teaches=("add-family-easy", "add-product-hard"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="factory", label="factory : PostalFactory", type_name="PostalFactory"),
            Actor(id="fulfilment", label="postal : Fulfilment", type_name="Fulfilment"),
            Actor(id="label", label="label : PostalLabel", type_name="PostalLabel"),
            Actor(id="tracker", label="tracker : PostalTracker", type_name="PostalTracker"),
        ),
        messages=(
            MessageSpec(
                "main",
                "factory",
                "new PostalFactory()",
                kind="create",
                at=("Shop.java", "return new PostalFactory();"),
            ),
            MessageSpec(
                "main",
                "fulfilment",
                "new Fulfilment(factory)",
                kind="create",
                at=("Shop.java", 'Fulfilment postal = new Fulfilment(carrierFor("postal"));'),
            ),
            MessageSpec(
                "main",
                "fulfilment",
                'ship("A-1001")',
                at=("Shop.java", 'postal.ship("A-1001");'),
            ),
            MessageSpec(
                "fulfilment",
                "factory",
                "createLabel(orderId)",
                at=("Fulfilment.java", "carrier.createLabel(orderId);"),
            ),
            MessageSpec(
                "factory",
                "label",
                "new PostalLabel(orderId)",
                kind="create",
                at=("PostalFactory.java", "return new PostalLabel(orderId);"),
            ),
            MessageSpec(
                "fulfilment",
                "factory",
                "createTracker()",
                at=("Fulfilment.java", "carrier.createTracker();"),
            ),
            MessageSpec(
                "factory",
                "tracker",
                "new PostalTracker()",
                kind="create",
                at=("PostalFactory.java", "return new PostalTracker();"),
            ),
            MessageSpec(
                "fulfilment",
                "label",
                "print()",
                at=("Fulfilment.java", "label.print()"),
            ),
            MessageSpec(
                "fulfilment",
                "tracker",
                "status(orderId)",
                note="same family as the label, by construction",
                at=("Fulfilment.java", "tracker.status(orderId);"),
            ),
        ),
    ),
    expected_output=(
        "[postal label] A-1001 | postal: A-1001 at the sorting office\n"
        "[courier label] A-1002 | courier: A-1002 out for delivery\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/abstract-factory",
    example_url="https://refactoring.guru/design-patterns/abstract-factory/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Abstract Factory, from p. 87 - the original "
        "formulation, including why new kinds of product are hard to support.",
    ],
)
