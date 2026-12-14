"""The Strategy pattern, refactored into place one step at a time.

Facts are cross-checked against
https://refactoring.guru/design-patterns/strategy and grounded in the Gang of
Four's original formulation. The example domain (interchangeable ways of pricing
delivery at checkout) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

CHECKOUT_PROBLEM = """\
public class Checkout {

    // One method knows how every delivery method is priced. A
    // new method, or a price change, means editing it again.
    public long total(long itemsCents, int grams, String method) {
        long shipping;
        if (method.equals("standard")) {
            shipping = 400 + grams / 10;
        } else if (method.equals("express")) {
            shipping = 900 + grams / 5;
        } else if (method.equals("pickup")) {
            shipping = 0;
        } else {
            throw new IllegalArgumentException(method);
        }
        return itemsCents + shipping;
    }
}
"""

SHIPPING_COST = """\
public interface ShippingCost {

    long cents(int grams);
}
"""

STANDARD = """\
public class StandardShipping implements ShippingCost {

    @Override
    public long cents(int grams) {
        return 400 + grams / 10;
    }
}
"""

EXPRESS = """\
public class ExpressShipping implements ShippingCost {

    @Override
    public long cents(int grams) {
        return 900 + grams / 5;
    }
}
"""

PICKUP = """\
public class StorePickup implements ShippingCost {

    @Override
    public long cents(int grams) {
        return 0;
    }
}
"""

RATES_AS_LAMBDAS = """\
public final class ShippingRates {

    // ShippingCost has a single method, so each strategy can be
    // a lambda: no class per algorithm.
    static final ShippingCost STANDARD = g -> 400 + g / 10;
    static final ShippingCost EXPRESS = g -> 900 + g / 5;
    static final ShippingCost PICKUP = g -> 0;

    private ShippingRates() {
    }
}
"""

CHECKOUT = """\
public class Checkout {

    private ShippingCost shipping = new StandardShipping();

    // Swappable at any time. Checkout no longer knows how any
    // delivery method is priced.
    public void useShipping(ShippingCost shipping) {
        this.shipping = shipping;
    }

    public long total(long itemsCents, int grams) {
        return itemsCents + shipping.cents(grams);
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        Checkout checkout = new Checkout();
        show("standard", checkout);

        checkout.useShipping(new ExpressShipping());
        show("express", checkout);

        checkout.useShipping(new StorePickup());
        show("pickup", checkout);
    }

    // The same order each time: 2000 cents of goods, 500 g.
    static void show(String label, Checkout checkout) {
        long total = checkout.total(2000, 500);
        System.out.println(label + ": " + total);
    }
}
"""

STRATEGY = build_pattern(
    id="strategy",
    name="Strategy",
    category=Category.BEHAVIORAL,
    intent=(
        "Put each of a family of interchangeable algorithms in its own class behind "
        "one interface, so the algorithm can be chosen and swapped at runtime."
    ),
    when_to_use=[
        "There are several ways of doing one job, and code picks between them with "
        "conditionals.",
        "The algorithm should be chosen, or changed, while the program runs.",
        "An algorithm's details should be hidden from the code that uses it, and tested "
        "on its own.",
        "Many similar classes differ only in how they perform some behaviour: extract it "
        "and merge the classes.",
    ],
    pitfalls=[
        "Clients must understand how strategies differ in order to choose one.",
        "For two algorithms that never change, extra classes and an interface are overkill.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="context", title="Context"),
        Lane(id="strategies", title="Strategies"),
    ],
    type_lanes={"Shop": "client", "Checkout": "context"},
    facts=[
        Fact(
            id="the-problem",
            text="A method that picks an algorithm with conditionals must change for "
            "every new algorithm, or every change to one.",
        ),
        Fact(
            id="one-interface",
            text="Strategies are interchangeable algorithms behind one interface.",
        ),
        Fact(
            id="class-per-algorithm",
            text="Each algorithm lives in its own class, so it can change and be tested "
            "alone.",
        ),
        Fact(
            id="lambdas",
            text="In Java, a single-method strategy interface lets each strategy be a lambda.",
        ),
        Fact(
            id="composition",
            text="The context holds a strategy and delegates to it: composition rather "
            "than inheritance.",
        ),
        Fact(
            id="swap-at-runtime",
            text="The strategy can be swapped while the program runs.",
        ),
        Fact(
            id="client-chooses",
            text="Clients must know how strategies differ in order to choose one.",
        ),
        Fact(
            id="overkill",
            text="For a couple of algorithms that rarely change, a conditional is simpler.",
        ),
        Fact(
            id="vs-state-template",
            text="State has the same shape but its states may switch themselves; "
            "Template Method varies steps by inheritance (static), Strategy by "
            "composition (runtime).",
        ),
    ],
    related=[
        Related(
            pattern_id="state",
            distinction="Same structure. The client picks a strategy; a state switches "
            "itself to its successor.",
        ),
        Related(
            pattern_id="template-method",
            distinction="Template Method alters parts of an algorithm by subclassing, "
            "decided at class level, so it is static. Strategy supplies behaviour as an "
            "object, so it can change at runtime.",
        ),
        Related(
            pattern_id="command",
            distinction="Both wrap behaviour in an object. A command is an operation to "
            "run later; a strategy is one way of doing a job.",
        ),
        Related(
            pattern_id="bridge",
            distinction="Bridge, State and Strategy share one shape, delegating to "
            "helper objects, and solve different problems.",
        ),
        Related(
            pattern_id="decorator",
            distinction="Decorator changes an object's skin by wrapping it; Strategy "
            "changes its guts by swapping a part.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: one method, every algorithm",
            role=StepRole.PITFALL,
            lane="context",
            explanation=(
                "Checkout prices standard, express and pickup delivery in one if-chain. "
                "A new delivery method, or a change to how one is priced, means editing "
                "this method, and none of the rules can be tested on its own."
            ),
            files={"Checkout.java": CHECKOUT_PROBLEM},
            teaches=("the-problem",),
        ),
        StepSpec(
            title="One interface for every way to price delivery",
            role=StepRole.DECLARATION,
            lane="strategies",
            explanation=(
                "ShippingCost is the one thing all delivery methods have in common: "
                "given a parcel's weight, a price."
            ),
            files={"ShippingCost.java": SHIPPING_COST},
            teaches=("one-interface",),
        ),
        StepSpec(
            title="Each algorithm on its own",
            role=StepRole.IMPLEMENTATION,
            lane="strategies",
            explanation=(
                "Each branch of the if-chain becomes a strategy. The walkthrough "
                "continues with a class per strategy."
            ),
            options=(
                OptionSpec(
                    key="classes",
                    title="A class per strategy",
                    explanation=(
                        "Each delivery method is a named class: easy to find, test, "
                        "document, and give fields to if a strategy needs settings."
                    ),
                    files={
                        "StandardShipping.java": STANDARD,
                        "ExpressShipping.java": EXPRESS,
                        "StorePickup.java": PICKUP,
                    },
                    recommended=True,
                ),
                OptionSpec(
                    key="lambdas",
                    title="Lambdas",
                    explanation=(
                        "The interface has a single method, so each strategy can be a "
                        "one-line lambda. Compact, and fine while each one stays short."
                    ),
                    files={"ShippingRates.java": RATES_AS_LAMBDAS},
                ),
            ),
            teaches=("class-per-algorithm", "lambdas"),
        ),
        StepSpec(
            title="The checkout delegates to a strategy",
            role=StepRole.CONNECTION,
            lane="context",
            explanation=(
                "Checkout holds one ShippingCost, standard by default, and asks it for "
                "the delivery price. The if-chain is gone, and the strategy can be "
                "swapped at any time."
            ),
            files={"Checkout.java": CHECKOUT},
            teaches=("composition", "swap-at-runtime"),
        ),
        StepSpec(
            title="Change delivery at checkout",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "The same 500 g order is priced three ways as the customer changes "
                "their mind: 2450, then 3000 by express, then 2000 for pickup."
            ),
            files={"Shop.java": SHOP},
            teaches=("swap-at-runtime", "client-chooses"),
        ),
        StepSpec(
            title="Run it: the client picks a strategy",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "The client, not the checkout, decides how delivery is priced: it creates "
                "an ExpressShipping and hands it over."
            ),
            reveal=Reveal.TRACE,
            trace_upto=2,
            teaches=("client-chooses",),
        ),
        StepSpec(
            title="Run it: the checkout delegates the price",
            role=StepRole.CLIENT,
            lane="context",
            explanation=(
                "Asked for a total, the checkout asks its strategy for the delivery "
                "price and adds it on. It never knows which strategy it holds."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("composition", "one-interface"),
        ),
        StepSpec(
            title="Know its neighbours and its cost",
            role=StepRole.PITFALL,
            lane="strategies",
            explanation=(
                "For two prices that never change, this is more code than the if-chain. "
                "State has the same shape, but states switch themselves; Template Method "
                "varies steps through subclasses instead of a swappable object."
            ),
            teaches=("overkill", "vs-state-template"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="checkout", label="checkout : Checkout", type_name="Checkout"),
            Actor(id="express", label=": ExpressShipping", type_name="ExpressShipping"),
        ),
        messages=(
            MessageSpec(
                "main",
                "express",
                "new ExpressShipping()",
                kind="create",
                at=("Shop.java", "checkout.useShipping(new ExpressShipping());"),
            ),
            MessageSpec(
                "main",
                "checkout",
                "useShipping(express)",
                at=("Shop.java", "checkout.useShipping(new ExpressShipping());"),
            ),
            MessageSpec(
                "main",
                "checkout",
                "total(2000, 500)",
                note="via show(...)",
                at=("Shop.java", "checkout.total(2000, 500)"),
            ),
            MessageSpec(
                "checkout",
                "express",
                "cents(500)",
                at=("Checkout.java", "shipping.cents(grams)"),
            ),
            MessageSpec("express", "checkout", "1000", kind="return"),
            MessageSpec("checkout", "main", "3000", kind="return", note="2000 + 1000"),
        ),
    ),
    expected_output="standard: 2450\nexpress: 3000\npickup: 2000\n",
    reference_url="https://refactoring.guru/design-patterns/strategy",
    example_url="https://refactoring.guru/design-patterns/strategy/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Strategy, from p. 315 - the original "
        "formulation, including when strategies are overkill.",
    ],
)
