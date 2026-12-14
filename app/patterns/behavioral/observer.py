"""The Observer pattern, refactored into place one step at a time.

Facts are cross-checked against
https://refactoring.guru/design-patterns/observer and grounded in the Gang of
Four's original formulation. The example domain (an order telling interested
parties when its status changes) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Lane, Related, Reveal, StepRole

EMAIL_PLAIN = """\
public class EmailAlert {

    public void send(String text) {
        System.out.println("email: " + text);
    }
}
"""

LOYALTY_PLAIN = """\
public class LoyaltyPoints {

    public void award(String orderId) {
        System.out.println("loyalty: 10 points for " + orderId);
    }
}
"""

ORDER_PROBLEM = """\
public class Order {

    private final String id;
    // The order knows every party that cares about it. A new
    // one (SMS, analytics) means editing Order once more.
    private final EmailAlert email = new EmailAlert();
    private final LoyaltyPoints loyalty = new LoyaltyPoints();

    public Order(String id) {
        this.id = id;
    }

    public void setStatus(String status) {
        email.send("order " + id + " is " + status);
        if (status.equals("delivered")) {
            loyalty.award(id);
        }
    }
}
"""

LISTENER_PUSH = """\
public interface OrderListener {

    // Push: the order sends what changed with the notice.
    void statusChanged(String orderId, String status);
}
"""

LISTENER_PULL = """\
public interface OrderListener {

    // Pull: listeners get the order itself and ask it for what
    // they need. Flexible, but now they depend on Order.
    void statusChanged(Order order);
}
"""

EMAIL = """\
public class EmailAlert implements OrderListener {

    @Override
    public void statusChanged(String orderId, String status) {
        send("order " + orderId + " is " + status);
    }

    public void send(String text) {
        System.out.println("email: " + text);
    }
}
"""

LOYALTY = """\
public class LoyaltyPoints implements OrderListener {

    // Hears every change, and reacts only to the ones it cares
    // about.
    @Override
    public void statusChanged(String orderId, String status) {
        if (status.equals("delivered")) {
            award(orderId);
        } else if (status.equals("returned")) {
            take(orderId);
        }
    }

    public void award(String orderId) {
        System.out.println("loyalty: 10 points for " + orderId);
    }

    public void take(String orderId) {
        System.out.println("loyalty: -10 points for " + orderId);
    }
}
"""

ORDER = """\
import java.util.ArrayList;
import java.util.List;

public class Order {

    private final String id;
    private final List<OrderListener> listeners;

    public Order(String id) {
        this.id = id;
        this.listeners = new ArrayList<>();
    }

    public void subscribe(OrderListener listener) {
        listeners.add(listener);
    }

    public void unsubscribe(OrderListener listener) {
        listeners.remove(listener);
    }

    // Knows only the interface: any number of listeners, of any
    // kind, added or removed while the program runs.
    public void setStatus(String status) {
        for (OrderListener listener : listeners) {
            listener.statusChanged(id, status);
        }
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        Order order = new Order("A-17");
        EmailAlert email = new EmailAlert();
        order.subscribe(email);
        order.subscribe(new LoyaltyPoints());

        order.setStatus("shipped");
        order.setStatus("delivered");

        order.unsubscribe(email);
        order.setStatus("returned");
    }
}
"""

OBSERVER = build_pattern(
    id="observer",
    name="Observer",
    category=Category.BEHAVIORAL,
    intent=(
        "Let objects subscribe to another object's events, so that when it changes, "
        "every subscriber is told automatically."
    ),
    when_to_use=[
        "Changes to one object should trigger reactions elsewhere, and the set of "
        "reacting objects is not known in advance or changes at runtime.",
        "An object should announce events without depending on the classes that react "
        "to them.",
    ],
    pitfalls=[
        "Subscribers are notified in no guaranteed order.",
        "A forgotten subscription keeps the subscriber alive and still receiving "
        "events (the lapsed listener problem).",
        "Chains of updates, where one notice triggers another, can be hard to follow "
        "and debug.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="publisher", title="Publisher"),
        Lane(id="subscribers", title="Subscribers"),
    ],
    type_lanes={
        "Shop": "client",
        "Order": "publisher",
        "EmailAlert": "subscribers",
        "LoyaltyPoints": "subscribers",
    },
    facts=[
        Fact(
            id="the-problem",
            text="A publisher that calls each interested party directly must change "
            "every time a party is added or removed.",
        ),
        Fact(
            id="listener-interface",
            text="Subscribers implement one interface, and the publisher depends only "
            "on that interface.",
        ),
        Fact(
            id="push-pull",
            text="Push sends the changed data with the notice; pull sends the publisher "
            "and lets each subscriber ask for what it needs.",
        ),
        Fact(
            id="react-selectively",
            text="Each subscriber decides which events it reacts to, and how.",
        ),
        Fact(
            id="subscribe-runtime",
            text="Subscribers can subscribe and unsubscribe while the program runs.",
        ),
        Fact(
            id="notify-all",
            text="On a change, the publisher notifies every current subscriber in turn.",
        ),
        Fact(
            id="no-order",
            text="Subscribers are notified in no guaranteed order; do not rely on one.",
        ),
        Fact(
            id="lapsed-listener",
            text="Subscriptions that are never removed keep subscribers alive and "
            "receiving events: a common memory leak.",
        ),
        Fact(
            id="vs-mediator",
            text="Observer sets up dynamic one-way links; a mediator centralises the "
            "rules between components. A popular mediator is built on Observer, but it "
            "need not be.",
        ),
    ],
    related=[
        Related(
            pattern_id="mediator",
            distinction="A mediator centralises how components interact. A popular "
            "mediator is built on Observer, but Observer alone has no central object.",
        ),
        Related(
            pattern_id="chain-of-responsibility",
            distinction="A chain passes a request along until one handler deals with "
            "it; Observer tells every subscriber at once.",
        ),
        Related(
            pattern_id="command",
            distinction="Command wires a sender to a receiver one way; Observer lets "
            "receivers subscribe and unsubscribe at runtime.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: an order that calls everyone",
            role=StepRole.PITFALL,
            lane="publisher",
            explanation=(
                "When an order's status changes, it emails the customer and awards "
                "loyalty points itself. Each new party that cares, an SMS sender or "
                "analytics, means editing Order again."
            ),
            files={
                "EmailAlert.java": EMAIL_PLAIN,
                "LoyaltyPoints.java": LOYALTY_PLAIN,
                "Order.java": ORDER_PROBLEM,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="One interface for everyone who cares",
            role=StepRole.DECLARATION,
            lane="subscribers",
            explanation=(
                "OrderListener is all an order will know about the parties that care. "
                "The walkthrough continues with the push model, where the notice "
                "carries the data."
            ),
            options=(
                OptionSpec(
                    key="push",
                    title="Push the data",
                    explanation=(
                        "The order sends its id and new status. Listeners stay "
                        "independent of Order, but receive only what the order chose "
                        "to send."
                    ),
                    files={"OrderListener.java": LISTENER_PUSH},
                    recommended=True,
                ),
                OptionSpec(
                    key="pull",
                    title="Pull from the order",
                    explanation=(
                        "The order sends itself, and each listener asks for what it "
                        "needs. More flexible, but every listener now depends on the "
                        "Order class."
                    ),
                    files={"OrderListener.java": LISTENER_PULL},
                ),
            ),
            teaches=("listener-interface", "push-pull"),
        ),
        StepSpec(
            title="The interested parties subscribe",
            role=StepRole.IMPLEMENTATION,
            lane="subscribers",
            explanation=(
                "The email alert and the loyalty scheme become listeners. Each hears "
                "every change; loyalty reacts only to deliveries and returns."
            ),
            files={"EmailAlert.java": EMAIL, "LoyaltyPoints.java": LOYALTY},
            teaches=("react-selectively",),
        ),
        StepSpec(
            title="The order keeps a subscriber list",
            role=StepRole.CONNECTION,
            lane="publisher",
            explanation=(
                "Order loses its email and loyalty fields and keeps a list of "
                "listeners. Anyone can subscribe or unsubscribe at any time, and a "
                "status change notifies whoever is on the list."
            ),
            files={"Order.java": ORDER},
            teaches=("subscribe-runtime", "notify-all"),
        ),
        StepSpec(
            title="Subscribe, change, unsubscribe",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Both listeners hear shipped and delivered. Then the email alert "
                "unsubscribes, so only loyalty hears about the return."
            ),
            files={"Shop.java": SHOP},
            teaches=("subscribe-runtime",),
        ),
        StepSpec(
            title="Run it: the order tells its first listener",
            role=StepRole.CLIENT,
            lane="publisher",
            explanation=(
                "Setting the status to delivered walks the subscriber list. The email "
                "alert is told first, and sends its email."
            ),
            reveal=Reveal.TRACE,
            trace_upto=2,
            teaches=("notify-all",),
        ),
        StepSpec(
            title="Run it: every listener reacts its own way",
            role=StepRole.CLIENT,
            lane="subscribers",
            explanation=(
                "Loyalty is told the same thing and awards points. The order never "
                "learns what either listener did with the news."
            ),
            reveal=Reveal.TRACE,
            trace_upto=4,
            teaches=("react-selectively", "listener-interface"),
        ),
        StepSpec(
            title="Know where subscriptions bite",
            role=StepRole.PITFALL,
            lane="publisher",
            explanation=(
                "Nothing promises who hears first. A listener that never unsubscribes "
                "stays in memory and keeps reacting. And a popular way to build a "
                "mediator, which holds the rules between components, is on this very "
                "pattern."
            ),
            teaches=("no-order", "lapsed-listener", "vs-mediator"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="order", label="order : Order", type_name="Order"),
            Actor(id="email", label="email : EmailAlert", type_name="EmailAlert"),
            Actor(id="loyalty", label=": LoyaltyPoints", type_name="LoyaltyPoints"),
        ),
        messages=(
            MessageSpec(
                "main",
                "order",
                'setStatus("delivered")',
                at=("Shop.java", 'order.setStatus("delivered");'),
            ),
            MessageSpec(
                "order",
                "email",
                "statusChanged(id, status)",
                note="sends the email",
                at=("Order.java", "listener.statusChanged(id, status);"),
            ),
            MessageSpec(
                "order",
                "loyalty",
                "statusChanged(id, status)",
                at=("Order.java", "listener.statusChanged(id, status);"),
            ),
            MessageSpec(
                "loyalty",
                "loyalty",
                "award(orderId)",
                kind="self",
                note="10 points",
                at=("LoyaltyPoints.java", "award(orderId);"),
            ),
        ),
        fragments=(Fragment(kind="loop", label="each listener", first=1, last=3),),
    ),
    expected_output=(
        "email: order A-17 is shipped\n"
        "email: order A-17 is delivered\n"
        "loyalty: 10 points for A-17\n"
        "loyalty: -10 points for A-17\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/observer",
    example_url="https://refactoring.guru/design-patterns/observer/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Observer, from p. 293 - the original "
        "formulation, including the push and pull models.",
    ],
)
