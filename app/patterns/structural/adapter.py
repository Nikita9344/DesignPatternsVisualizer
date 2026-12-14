"""The Adapter pattern, refactored into place one step at a time.

Content is cross-checked against https://refactoring.guru/design-patterns/adapter
and grounded in the Gang of Four's original formulation. The example domain (a
third-party carrier API that quotes dollars for kilograms, in a store whose
code expects cents for grams) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

SHIPPING_QUOTE = """\
public interface ShippingQuote {

    // Price in cents to ship a parcel of `grams` grams.
    long priceCents(String postcode, int grams);
}
"""

FLAT_RATE = """\
public class FlatRateQuote implements ShippingQuote {

    @Override
    public long priceCents(String postcode, int grams) {
        return 499;
    }
}
"""

LEGACY_CARRIER = """\
// Third-party code: we cannot change it.
public class LegacyCarrier {

    // Dollars, for a weight in kilograms.
    public double quote(String zip, double kilograms) {
        return 3.0 + 1.5 * kilograms;
    }
}
"""

CHECKOUT_PROBLEM = """\
public class Checkout {

    private final ShippingQuote flatRate = new FlatRateQuote();
    private final LegacyCarrier carrier = new LegacyCarrier();

    long shipping(String postcode, int grams, boolean useApi) {
        if (useApi) {
            // Unit conversions leak into business logic, and
            // every caller of the carrier has to repeat them.
            double kilograms = grams / 1000.0;
            double dollars = carrier.quote(postcode, kilograms);
            return Math.round(dollars * 100);
        }
        return flatRate.priceCents(postcode, grams);
    }
}
"""

OBJECT_ADAPTER = """\
public class CarrierAdapter implements ShippingQuote {

    private final LegacyCarrier carrier;

    public CarrierAdapter(LegacyCarrier carrier) {
        this.carrier = carrier;
    }

    // Translate the call and its data: grams to kilograms on
    // the way in, dollars to cents on the way out.
    @Override
    public long priceCents(String postcode, int grams) {
        double dollars = carrier.quote(postcode, grams / 1000.0);
        return Math.round(dollars * 100);
    }
}
"""

CLASS_ADAPTER = """\
public class CarrierAdapter extends LegacyCarrier
        implements ShippingQuote {

    // Inherits quote() instead of wrapping an object, so it
    // only works with this one class, and not if it is final.
    @Override
    public long priceCents(String postcode, int grams) {
        double dollars = quote(postcode, grams / 1000.0);
        return Math.round(dollars * 100);
    }
}
"""

CHECKOUT_DEPENDS_ON_INTERFACE = """\
public class Checkout {

    private final ShippingQuote quote;

    public Checkout(ShippingQuote quote) {
        this.quote = quote;
    }

    long shipping(String postcode, int grams) {
        return quote.priceCents(postcode, grams);
    }
}
"""

CHECKOUT = """\
public class Checkout {

    private final ShippingQuote quote;

    public Checkout(ShippingQuote quote) {
        this.quote = quote;
    }

    long shipping(String postcode, int grams) {
        return quote.priceCents(postcode, grams);
    }

    public static void main(String[] args) {
        Checkout flat = new Checkout(new FlatRateQuote());
        LegacyCarrier api = new LegacyCarrier();
        Checkout carrier = new Checkout(new CarrierAdapter(api));

        long flatCents = flat.shipping("N1 9GU", 1200);
        long carrierCents = carrier.shipping("N1 9GU", 1200);
        System.out.println("flat rate: " + flatCents);
        System.out.println("carrier: " + carrierCents);
    }
}
"""

ADAPTER = build_pattern(
    id="adapter",
    name="Adapter",
    category=Category.STRUCTURAL,
    intent=(
        "Let code that expects one interface work with a class that offers a different "
        "one, by translating between them."
    ),
    when_to_use=[
        "You want to use an existing class, often third-party or legacy, whose "
        "interface does not match the one your code expects.",
        "Several existing subclasses lack some common functionality that cannot be added "
        "to their superclass: wrap them in an adapter instead of extending each one (a "
        "shape that looks much like Decorator).",
        "The class you are adapting cannot or should not be changed.",
    ],
    pitfalls=[
        "Every adapter is one more class. If you own the service, changing it may be simpler.",
        "Adapters that start doing real work stop being adapters. Keep them to "
        "translating calls and data.",
        "Chains of adapters translating translations are a sign the interfaces need "
        "rethinking.",
    ],
    lanes=[
        Lane(id="yours", title="Your code"),
        Lane(id="adapter", title="Adapter"),
        Lane(id="theirs", title="Third-party"),
    ],
    type_lanes={
        "ShippingQuote": "yours",
        "FlatRateQuote": "yours",
        "Checkout": "yours",
        "CarrierAdapter": "adapter",
        "LegacyCarrier": "theirs",
    },
    facts=[
        Fact(
            id="the-problem",
            text="Calling an incompatible class directly spreads translation code "
            "through your business logic.",
        ),
        Fact(
            id="matches-expected-interface",
            text="An adapter implements the interface your code already expects, "
            "without changing your code or the service.",
        ),
        Fact(
            id="wraps-one",
            text="It wraps one service object and translates each call, and its data, "
            "into the service's terms.",
        ),
        Fact(
            id="service-unaware",
            text="The wrapped service never knows the adapter exists; it is often code "
            "you cannot change.",
        ),
        Fact(
            id="client-sees-interface",
            text="Client code depends only on the interface, so an adapter and a native "
            "implementation are interchangeable.",
        ),
        Fact(
            id="only-translation",
            text="An adapter should only translate interfaces and data; the real work "
            "stays in the service.",
        ),
        Fact(
            id="object-vs-class",
            text="An object adapter wraps an instance and works with any subclass. A "
            "class adapter inherits from the service, which in Java only works when "
            "the expected type is an interface and the service class is not final.",
        ),
        Fact(
            id="vs-decorator-proxy",
            text="Adapter changes the interface. Decorator keeps it and adds behaviour; "
            "Proxy keeps it and controls access.",
        ),
    ],
    related=[
        Related(
            pattern_id="decorator",
            distinction="Decorator keeps the interface and adds behaviour, and "
            "decorators can stack. Adapter changes the interface.",
        ),
        Related(
            pattern_id="proxy",
            distinction="Proxy offers exactly the same interface as its service. "
            "Adapter offers a different one.",
        ),
        Related(
            pattern_id="facade",
            distinction="Facade defines a new, simpler interface over a whole subsystem. "
            "Adapter makes one existing interface usable.",
        ),
        Related(
            pattern_id="bridge",
            distinction="Bridge is designed up front to let two hierarchies vary. Adapter "
            "retrofits classes that were never meant to fit.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: translation in the business logic",
            role=StepRole.PITFALL,
            lane="yours",
            explanation=(
                "Your code prices shipping through ShippingQuote, in cents per gram. "
                "The new carrier's library quotes dollars per kilogram, and you cannot "
                "change it. So Checkout converts units inline, and so will every other "
                "place that wants a carrier quote."
            ),
            files={
                "ShippingQuote.java": SHIPPING_QUOTE,
                "FlatRateQuote.java": FLAT_RATE,
                "LegacyCarrier.java": LEGACY_CARRIER,
                "Checkout.java": CHECKOUT_PROBLEM,
            },
            teaches=("the-problem", "service-unaware"),
        ),
        StepSpec(
            title="Wrap the service in an adapter",
            role=StepRole.IMPLEMENTATION,
            lane="adapter",
            explanation=(
                "CarrierAdapter implements the interface your code expects and "
                "translates each call into the carrier's terms, converting the data "
                "both ways. The walkthrough continues with an object adapter; the tabs "
                "show the class-adapter alternative."
            ),
            options=(
                OptionSpec(
                    key="object-adapter",
                    title="Object adapter",
                    explanation=(
                        "Holds a LegacyCarrier and delegates to it. Composition means it "
                        "works with any LegacyCarrier, including subclasses, and does not "
                        "care whether the class is final."
                    ),
                    files={"CarrierAdapter.java": OBJECT_ADAPTER},
                    recommended=True,
                ),
                OptionSpec(
                    key="class-adapter",
                    title="Class adapter",
                    explanation=(
                        "Extends LegacyCarrier and implements ShippingQuote at once. Java "
                        "allows this only because ShippingQuote is an interface. It ties "
                        "the adapter to one concrete class and breaks if that class is "
                        "final."
                    ),
                    files={"CarrierAdapter.java": CLASS_ADAPTER},
                ),
            ),
            teaches=(
                "matches-expected-interface",
                "wraps-one",
                "only-translation",
                "object-vs-class",
            ),
        ),
        StepSpec(
            title="Depend only on the expected interface",
            role=StepRole.CONNECTION,
            lane="yours",
            explanation=(
                "Checkout now receives any ShippingQuote and calls it. The conversions "
                "are gone from it, and it cannot tell the flat rate from the adapted "
                "carrier."
            ),
            files={"Checkout.java": CHECKOUT_DEPENDS_ON_INTERFACE},
            teaches=("client-sees-interface",),
        ),
        StepSpec(
            title="Plug in either implementation",
            role=StepRole.CLIENT,
            lane="yours",
            explanation=(
                "main builds one Checkout with the flat rate and one with the adapted "
                "carrier. Same Checkout code, two very different services behind it."
            ),
            files={"Checkout.java": CHECKOUT},
            teaches=("client-sees-interface", "matches-expected-interface"),
        ),
        StepSpec(
            title="Run it: the adapter translates",
            role=StepRole.CLIENT,
            lane="adapter",
            explanation=(
                "Checkout asks for a price in cents for 1200 grams. The adapter calls "
                "the carrier with 1.2 kilograms, gets 4.8 dollars back, and returns 480 "
                "cents. Neither side ever saw the other's units."
            ),
            reveal=Reveal.TRACE,
            trace_upto=5,
            teaches=("wraps-one", "service-unaware"),
        ),
        StepSpec(
            title="Know its neighbours",
            role=StepRole.PITFALL,
            lane="adapter",
            explanation=(
                "Three patterns wrap an object, and they are easy to confuse. Adapter "
                "changes the interface. Decorator keeps it and adds behaviour. Proxy "
                "keeps it and controls access. Keep an adapter to translation; once it "
                "starts doing real work, it is something else."
            ),
            teaches=("vs-decorator-proxy", "only-translation"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Checkout"),
            Actor(id="checkout", label="carrier : Checkout", type_name="Checkout"),
            Actor(id="adapter", label="adapter : CarrierAdapter", type_name="CarrierAdapter"),
            Actor(id="api", label="api : LegacyCarrier", type_name="LegacyCarrier"),
        ),
        messages=(
            MessageSpec(
                "main",
                "checkout",
                'shipping("N1 9GU", 1200)',
                at=("Checkout.java", 'long carrierCents = carrier.shipping("N1 9GU", 1200);'),
            ),
            MessageSpec(
                "checkout",
                "adapter",
                "priceCents(postcode, 1200)",
                at=("Checkout.java", "return quote.priceCents(postcode, grams);"),
            ),
            MessageSpec(
                "adapter",
                "api",
                "quote(zip, 1.2)",
                note="grams become kilograms",
                at=("CarrierAdapter.java", "double dollars = carrier.quote("),
            ),
            MessageSpec("api", "adapter", "4.8 dollars", kind="return"),
            MessageSpec(
                "adapter",
                "checkout",
                "480 cents",
                kind="return",
                note="dollars become cents",
            ),
        ),
    ),
    expected_output="flat rate: 499\ncarrier: 480\n",
    reference_url="https://refactoring.guru/design-patterns/adapter",
    example_url="https://refactoring.guru/design-patterns/adapter/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Adapter, pp. 139-150 - the original "
        "formulation, with both class and object adapters.",
    ],
)
