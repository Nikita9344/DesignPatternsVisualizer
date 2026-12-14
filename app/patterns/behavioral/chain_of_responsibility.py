"""The Chain of Responsibility pattern, refactored into place one step at a time.

Facts are cross-checked against
https://refactoring.guru/design-patterns/chain-of-responsibility and grounded in
the Gang of Four's original formulation. The example domain (checks an order
must pass before it is accepted) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Related, Reveal, StepRole

ORDER = """\
public class Order {

    final String sku;
    final int quantity;
    final String country;

    public Order(String sku, int quantity, String country) {
        this.sku = sku;
        this.quantity = quantity;
        this.country = country;
    }
}
"""

CHECKOUT_PROBLEM = """\
public class Checkout {

    // Every rule lives in this one method. Adding, removing or
    // reordering a check means editing it yet again.
    public String place(Order order) {
        if (order.quantity <= 0) {
            return "rejected: empty order";
        }
        if (order.quantity > 5) {
            return "rejected: only 5 in stock";
        }
        if (!order.country.equals("NL")) {
            return "rejected: we do not ship to " + order.country;
        }
        return "accepted";
    }
}
"""

CHECK_STOPS = """\
public abstract class OrderCheck {

    private OrderCheck next;

    // Returns its argument, so a chain reads in order:
    // first.then(second).then(third)
    public OrderCheck then(OrderCheck next) {
        this.next = next;
        return next;
    }

    // The first problem found ends the walk down the chain.
    public String check(Order order) {
        String problem = problem(order);
        if (problem != null) {
            return "rejected: " + problem;
        }
        return next == null ? "accepted" : next.check(order);
    }

    protected abstract String problem(Order order);
}
"""

CHECK_EVERYONE = """\
public abstract class OrderCheck {

    private OrderCheck next;

    public OrderCheck then(OrderCheck next) {
        this.next = next;
        return next;
    }

    // Every link runs, whatever the ones before it found, and
    // the problems are collected. Empty means the order is fine.
    public String check(Order order) {
        String problem = problem(order);
        String rest = next == null ? "" : next.check(order);
        if (problem == null) {
            return rest;
        }
        return rest.isEmpty() ? problem : problem + "; " + rest;
    }

    protected abstract String problem(Order order);
}
"""

QUANTITY_CHECK = """\
public class QuantityCheck extends OrderCheck {

    @Override
    protected String problem(Order order) {
        return order.quantity <= 0 ? "empty order" : null;
    }
}
"""

STOCK_CHECK = """\
public class StockCheck extends OrderCheck {

    private final int inStock;

    public StockCheck(int inStock) {
        this.inStock = inStock;
    }

    @Override
    protected String problem(Order order) {
        if (order.quantity > inStock) {
            return "only " + inStock + " in stock";
        }
        return null;
    }
}
"""

SHIPPING_CHECK = """\
public class ShippingCheck extends OrderCheck {

    private final String country;

    public ShippingCheck(String country) {
        this.country = country;
    }

    @Override
    protected String problem(Order order) {
        if (!order.country.equals(country)) {
            return "we do not ship to " + order.country;
        }
        return null;
    }
}
"""

CHECKOUT = """\
public class Checkout {

    private final OrderCheck checks;

    // Knows only the first link: not which check will answer,
    // nor how many checks there are.
    public Checkout(OrderCheck checks) {
        this.checks = checks;
    }

    public String place(Order order) {
        return checks.check(order);
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        OrderCheck checks = new QuantityCheck();
        checks.then(new StockCheck(5))
            .then(new ShippingCheck("NL"));
        Checkout checkout = new Checkout(checks);

        Order[] orders = {
            new Order("MUG-1", 2, "NL"),
            new Order("MUG-1", 9, "NL"),
            new Order("MUG-1", 1, "US"),
        };
        for (Order order : orders) {
            System.out.println(checkout.place(order));
        }
    }
}
"""

CHAIN_OF_RESPONSIBILITY = build_pattern(
    id="chain-of-responsibility",
    name="Chain of Responsibility",
    category=Category.BEHAVIORAL,
    intent=(
        "Pass a request along a chain of handlers; each one either deals with it or "
        "hands it to the next."
    ),
    when_to_use=[
        "A request must go through several checks or processing steps, and which ones "
        "(and in what order) should be configurable.",
        "You want to add, remove or reorder steps without touching the code that sends "
        "the request.",
        "More than one object may handle a request, and the sender should not need to "
        "know which.",
    ],
    pitfalls=[
        "Nothing guarantees a request is handled: it can fall off the end of the chain.",
        "The order of the links matters, and a mis-wired chain fails quietly.",
        "Long chains are hard to debug: the path a request took is not visible in the "
        "code that sent it.",
    ],
    # The handlers sit under their base class, between the sender and the
    # order they inspect, rather than in one long row.
    layout={
        "Checkout": (0, 0),
        "OrderCheck": (1, 0),
        "Order": (2, 0),
        "QuantityCheck": (0, 1),
        "StockCheck": (1, 1),
        "ShippingCheck": (2, 1),
        "Shop": (0, 2),
    },
    facts=[
        Fact(
            id="the-problem",
            text="When every rule lives in one method, adding or reordering a rule means "
            "editing that method each time.",
        ),
        Fact(
            id="one-interface",
            text="Every handler shares one interface, so the sender talks only to the "
            "first link and never learns which one answers.",
        ),
        Fact(
            id="next-link",
            text="Each handler holds a reference to the next one; a base class usually "
            "keeps that link and the passing-on logic.",
        ),
        Fact(
            id="stop-or-pass",
            text="Each handler decides: deal with the request (and stop), or pass it "
            "on to the next link.",
        ),
        Fact(
            id="or-everyone",
            text="A common variant lets every handler act and always passes on, like a "
            "pipeline of filters.",
        ),
        Fact(
            id="one-rule-each",
            text="Each handler does one job and knows nothing about the others "
            "(single responsibility).",
        ),
        Fact(
            id="runtime-assembly",
            text="The client assembles the chain, so links can be added, removed or "
            "reordered without changing any handler.",
        ),
        Fact(
            id="order-matters",
            text="Link order matters: put cheap or decisive checks first.",
        ),
        Fact(
            id="unhandled",
            text="A request can reach the end of the chain unhandled; decide what the "
            "end of the chain means.",
        ),
        Fact(
            id="vs-decorator",
            text="Decorators always pass the call on; a handler in a chain may stop it.",
        ),
    ],
    related=[
        Related(
            pattern_id="decorator",
            distinction="Similar linked structure, but a decorator always delegates and "
            "adds behaviour; a handler may end the request.",
        ),
        Related(
            pattern_id="command",
            distinction="Handlers can be implemented as commands run over one context, "
            "or the request itself can be a command passed down the chain.",
        ),
        Related(
            pattern_id="composite",
            distinction="A chain often follows a composite tree upwards, each child "
            "passing a request to its parent.",
        ),
        Related(
            pattern_id="mediator",
            distinction="Mediator removes direct links between senders and receivers: "
            "they talk only through it. A chain hands one request along until a handler "
            "takes it.",
        ),
        Related(
            pattern_id="observer",
            distinction="Observer lets receivers subscribe and unsubscribe at will; a "
            "chain passes each request along until one handler deals with it.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: every rule in one method",
            role=StepRole.PITFALL,
            explanation=(
                "Checkout checks the quantity, the stock and the shipping country in one "
                "growing if-chain. Each new rule, or a change of order, means editing this "
                "method again, and the rules cannot be reused or tested apart."
            ),
            files={"Order.java": ORDER, "Checkout.java": CHECKOUT_PROBLEM},
            teaches=("the-problem",),
        ),
        StepSpec(
            title="A check that knows the next one",
            role=StepRole.DECLARATION,
            explanation=(
                "OrderCheck is the shared shape of every rule. It holds a link to the next "
                "check and the logic to pass an order on; subclasses only say what, if "
                "anything, is wrong. The walkthrough continues with a chain that stops at "
                "the first problem."
            ),
            options=(
                OptionSpec(
                    key="stop",
                    title="Stops at the first problem",
                    explanation=(
                        "A check that finds a problem answers, and the rest never run. "
                        "This is the classic Gang of Four chain: one handler deals with "
                        "the request."
                    ),
                    files={"OrderCheck.java": CHECK_STOPS},
                    recommended=True,
                ),
                OptionSpec(
                    key="everyone",
                    title="Every check runs",
                    explanation=(
                        "Each check always passes the order on, and every problem is "
                        "reported. Useful for validation forms or request filters, where "
                        "every step should have its say."
                    ),
                    files={"OrderCheck.java": CHECK_EVERYONE},
                ),
            ),
            teaches=("next-link", "stop-or-pass", "or-everyone"),
        ),
        StepSpec(
            title="One class per rule",
            role=StepRole.IMPLEMENTATION,
            explanation=(
                "Each rule becomes its own small check. None of them knows which checks "
                "come before or after it, so each can be tested, reused and reordered "
                "alone."
            ),
            files={
                "QuantityCheck.java": QUANTITY_CHECK,
                "StockCheck.java": STOCK_CHECK,
                "ShippingCheck.java": SHIPPING_CHECK,
            },
            teaches=("one-rule-each",),
        ),
        StepSpec(
            title="The sender knows only the first link",
            role=StepRole.CONNECTION,
            explanation=(
                "Checkout keeps one OrderCheck and asks it. The if-chain is gone, and "
                "Checkout no longer changes when a rule does."
            ),
            files={"Checkout.java": CHECKOUT},
            teaches=("one-interface",),
        ),
        StepSpec(
            title="Assemble the chain",
            role=StepRole.CLIENT,
            explanation=(
                "The client links the checks together, cheapest first, and hands the head "
                "of the chain to Checkout. Three orders go through: one passes, one is "
                "stopped by the stock check, one by the shipping check."
            ),
            files={"Shop.java": SHOP},
            teaches=("runtime-assembly", "order-matters"),
        ),
        StepSpec(
            title="Run it: the order travels down the chain",
            role=StepRole.CLIENT,
            explanation=(
                "Follow the second order, 9 mugs. The quantity check finds nothing wrong, "
                "so it passes the order on to the next link."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("next-link", "one-interface"),
        ),
        StepSpec(
            title="Run it: the stock check stops it",
            role=StepRole.CLIENT,
            explanation=(
                "Only 5 are in stock, so the stock check answers and the answer travels "
                "back. The shipping check never runs for this order."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("stop-or-pass",),
        ),
        StepSpec(
            title="Know where it can go wrong",
            role=StepRole.PITFALL,
            explanation=(
                "If no link deals with a request, it falls off the end, so decide what "
                "the end means (here: accepted). A mis-ordered chain fails quietly. And "
                "unlike Decorator, whose layers always pass the call on, a link here may "
                "end it."
            ),
            teaches=("unhandled", "order-matters", "vs-decorator"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="checkout", label="checkout : Checkout", type_name="Checkout"),
            Actor(id="quantity", label=": QuantityCheck", type_name="QuantityCheck"),
            Actor(id="stock", label=": StockCheck", type_name="StockCheck"),
            Actor(id="shipping", label=": ShippingCheck", type_name="ShippingCheck"),
        ),
        messages=(
            MessageSpec(
                "main",
                "checkout",
                "place(order)",
                note="9 mugs",
                at=("Shop.java", "System.out.println(checkout.place(order));"),
            ),
            MessageSpec(
                "checkout",
                "quantity",
                "check(order)",
                at=("Checkout.java", "return checks.check(order);"),
            ),
            MessageSpec(
                "quantity",
                "stock",
                "check(order)",
                note="nothing wrong: pass it on",
                at=("OrderCheck.java", ": next.check(order);"),
            ),
            MessageSpec(
                "stock",
                "quantity",
                '"rejected: only 5 in stock"',
                kind="return",
                note="stops here",
            ),
            MessageSpec("quantity", "checkout", "the same answer", kind="return"),
            MessageSpec("checkout", "main", "the same answer", kind="return"),
        ),
    ),
    expected_output=("accepted\nrejected: only 5 in stock\nrejected: we do not ship to US\n"),
    reference_url="https://refactoring.guru/design-patterns/chain-of-responsibility",
    example_url="https://refactoring.guru/design-patterns/chain-of-responsibility/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Chain of Responsibility, from p. 223 - the "
        "original formulation, including unhandled requests.",
    ],
)
