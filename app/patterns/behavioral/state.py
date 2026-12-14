"""The State pattern, refactored into place one step at a time.

Facts are cross-checked against https://refactoring.guru/design-patterns/state
and grounded in the Gang of Four's original formulation. The example domain (an
order's lifecycle, from placed to delivered or cancelled) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import (
    Actor,
    Category,
    EdgeKind,
    Fact,
    Graph,
    GraphEdge,
    GraphNode,
    NodeKind,
    Related,
    Reveal,
    StepRole,
)

ORDER_PROBLEM = """\
public class Order {

    private String status = "placed";

    // Every action re-checks the status, and every new status
    // means editing every one of these methods.
    public void pay() {
        if (status.equals("placed")) {
            status = "paid";
        } else {
            refuse("pay");
        }
    }

    public void ship() {
        if (status.equals("paid")) {
            status = "shipped";
        } else {
            refuse("ship");
        }
    }

    public void deliver() {
        if (status.equals("shipped")) {
            status = "delivered";
        } else {
            refuse("deliver");
        }
    }

    public void cancel() {
        if (status.equals("placed") || status.equals("paid")) {
            status = "cancelled";
        } else {
            refuse("cancel");
        }
    }

    private void refuse(String action) {
        System.out.printf("cannot %s when %s%n", action, status);
    }

    public String status() {
        return status;
    }
}
"""

STATE_RETURNS = """\
public abstract class OrderState {

    // By default an action is refused. Each state overrides
    // only the actions that make sense in it, and returns the
    // state that comes next.
    public OrderState pay() {
        return refuse("pay");
    }

    public OrderState ship() {
        return refuse("ship");
    }

    public OrderState deliver() {
        return refuse("deliver");
    }

    public OrderState cancel() {
        return refuse("cancel");
    }

    public abstract String name();

    private OrderState refuse(String action) {
        System.out.printf("cannot %s when %s%n", action, name());
        return this;
    }
}
"""

STATE_CHANGES_CONTEXT = """\
public abstract class OrderState {

    // Each state is handed the order and moves it on itself,
    // with order.moveTo(...). States now depend on Order.
    public void pay(Order order) {
        refuse("pay");
    }

    public void ship(Order order) {
        refuse("ship");
    }

    public void deliver(Order order) {
        refuse("deliver");
    }

    public void cancel(Order order) {
        refuse("cancel");
    }

    public abstract String name();

    private void refuse(String action) {
        System.out.printf("cannot %s when %s%n", action, name());
    }
}
"""


def _state(name: str, label: str, moves: dict[str, str]) -> str:
    methods = "".join(
        f"""    @Override
    public OrderState {action}() {{
        return new {target}();
    }}

"""
        for action, target in moves.items()
    )
    return f"""\
public class {name} extends OrderState {{

{methods}    @Override
    public String name() {{
        return "{label}";
    }}
}}
"""


# One source of truth for the lifecycle: the Java below and the state
# diagram are both generated from it, and a test checks they agree.
LIFECYCLE = {
    "Placed": ("placed", {"pay": "Paid", "cancel": "Cancelled"}),
    "Paid": ("paid", {"ship": "Shipped", "cancel": "Cancelled"}),
    "Shipped": ("shipped", {"deliver": "Delivered"}),
    "Delivered": ("delivered", {}),
    "Cancelled": ("cancelled", {}),
}
STATES = {f"{name}.java": _state(name, *spec) for name, spec in LIFECYCLE.items()}

ORDER = """\
public class Order {

    private OrderState state = new Placed();

    // No status checks left: the current state decides what
    // each action means, and which state comes next.
    public void pay() {
        state = state.pay();
    }

    public void ship() {
        state = state.ship();
    }

    public void deliver() {
        state = state.deliver();
    }

    public void cancel() {
        state = state.cancel();
    }

    public String status() {
        return state.name();
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        Order order = new Order();
        order.pay();
        order.ship();
        order.cancel();
        order.deliver();
        System.out.println("order is " + order.status());
    }
}
"""

STATE_CELLS = {
    "Placed": (0, 0),
    "Paid": (1, 0),
    "Shipped": (2, 0),
    "Delivered": (3, 0),
    "Cancelled": (1, 1),
}

LIFECYCLE_DIAGRAM = Graph(
    nodes=[
        GraphNode(
            id=name,
            label=label,
            kind=NodeKind.STATE,
            col=STATE_CELLS[name][0],
            row=STATE_CELLS[name][1],
            role=StepRole.IMPLEMENTATION,
        )
        for name, (label, _) in LIFECYCLE.items()
    ],
    edges=[
        GraphEdge(source=name, target=target, kind=EdgeKind.TRANSITION, label=f"{action}()")
        for name, (_, moves) in LIFECYCLE.items()
        for action, target in moves.items()
    ],
)

STATE = build_pattern(
    id="state",
    name="State",
    category=Category.BEHAVIORAL,
    intent=(
        "Let an object change its behaviour when its internal state changes, by "
        "giving each state its own class."
    ),
    when_to_use=[
        "An object behaves differently depending on its state, there are many states, "
        "and the state-specific code changes often.",
        "Methods are full of conditionals on a status field, repeated across the class.",
        "New states are expected, and adding one should not mean editing every method.",
        "Similar states and transitions repeat code that could move into shared base classes.",
    ],
    pitfalls=[
        "For a few states that rarely change, a class per state is overkill: a switch "
        "is clearer.",
        "Transitions are spread over the state classes, so the whole machine is "
        "visible only in a diagram.",
    ],
    layout={
        "Order": (0, 0),
        "OrderState": (1, 0),
        "Placed": (0, 1),
        "Paid": (1, 1),
        "Shipped": (2, 1),
        "Shop": (0, 2),
        "Cancelled": (1, 2),
        "Delivered": (2, 2),
    },
    state_machine=LIFECYCLE_DIAGRAM,
    facts=[
        Fact(
            id="the-problem",
            text="Status checks repeated in every method mean each new status touches "
            "every method.",
        ),
        Fact(
            id="state-machine",
            text="The object has a finite set of states, and actions move it from one "
            "to another: a state machine.",
        ),
        Fact(
            id="refuse-by-default",
            text="A base state class can refuse every action by default, so each state "
            "overrides only what it allows.",
        ),
        Fact(
            id="who-transitions",
            text="Transitions can be decided by the states (returning the next one, or "
            "telling the context), by the context itself, or by the client; whichever "
            "code does it depends on the concrete states.",
        ),
        Fact(
            id="state-classes",
            text="Each state is a class holding the behaviour for that state only.",
        ),
        Fact(
            id="delegation",
            text="The context keeps a current state object and delegates every action to it.",
        ),
        Fact(
            id="add-a-state",
            text="Adding a state means adding a class, not editing conditionals across "
            "the context.",
        ),
        Fact(
            id="overkill",
            text="For a few states that rarely change, a class per state is overkill.",
        ),
        Fact(
            id="vs-strategy",
            text="State can be seen as an extension of Strategy: strategies are "
            "independent and unaware of each other, while states may know each other and "
            "change the context's state themselves.",
        ),
        Fact(
            id="shared-states",
            text="States with no fields of their own can be shared by every context, "
            "as flyweights or singletons.",
        ),
    ],
    related=[
        Related(
            pattern_id="strategy",
            distinction="Same structure. Strategies are independent of each other; "
            "states may switch the context to the next state themselves.",
        ),
        Related(
            pattern_id="flyweight",
            distinction="State objects with no fields can be shared between contexts, "
            "as flyweights.",
        ),
        Related(
            pattern_id="bridge",
            distinction="Bridge, State and Strategy share one shape, delegating to "
            "helper objects, and solve different problems.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: status checks everywhere",
            role=StepRole.PITFALL,
            explanation=(
                "Every action on the order first asks which status it is in. Adding a "
                "status, say 'returned', means editing every method, and the rules for "
                "one status are scattered across all of them."
            ),
            files={"Order.java": ORDER_PROBLEM},
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Draw the lifecycle first",
            role=StepRole.DECLARATION,
            explanation=(
                "An order is always in exactly one of five states, and each action moves "
                "it along an arrow. Placed is where every order starts; delivered and "
                "cancelled are where it ends. Any action without an arrow is refused."
            ),
            reveal=Reveal.STATES,
            teaches=("state-machine",),
        ),
        StepSpec(
            title="A base state that refuses by default",
            role=StepRole.DECLARATION,
            explanation=(
                "OrderState lists every action and refuses all of them, so a state class "
                "only overrides the actions it allows. The walkthrough continues with "
                "states that return the next state."
            ),
            options=(
                OptionSpec(
                    key="returns",
                    title="States return the next state",
                    explanation=(
                        "An action returns the state to move to, and the order stores "
                        "it. States never touch the order, so they hold no reference "
                        "to it and are easy to test."
                    ),
                    files={"OrderState.java": STATE_RETURNS},
                    recommended=True,
                ),
                OptionSpec(
                    key="context",
                    title="States move the order themselves",
                    explanation=(
                        "Each action receives the order and calls order.moveTo(...). "
                        "Closer to the Gang of Four's sketch, but states and order now "
                        "depend on each other."
                    ),
                    files={"OrderState.java": STATE_CHANGES_CONTEXT},
                ),
            ),
            teaches=("refuse-by-default", "who-transitions"),
        ),
        StepSpec(
            title="One class per state",
            role=StepRole.IMPLEMENTATION,
            explanation=(
                "Each arrow on the lifecycle becomes one overridden method: Placed allows "
                "pay and cancel, Paid allows ship and cancel, Shipped allows deliver. The "
                "two final states allow nothing."
            ),
            files=STATES,
            teaches=("state-classes",),
        ),
        StepSpec(
            title="The order delegates to its state",
            role=StepRole.CONNECTION,
            explanation=(
                "Order keeps one current state, starting at Placed, and hands every "
                "action to it. All the status checks are gone."
            ),
            files={"Order.java": ORDER},
            teaches=("delegation",),
        ),
        StepSpec(
            title="Try a forbidden action",
            role=StepRole.CLIENT,
            explanation=(
                "Pay and ship succeed. Cancelling a shipped order is refused, because "
                "Shipped does not allow it. Delivering still works."
            ),
            files={"Shop.java": SHOP},
            teaches=("delegation",),
        ),
        StepSpec(
            title="Run it: the shipped state refuses",
            role=StepRole.CLIENT,
            explanation=(
                "The order passes cancel to its Shipped state. Shipped never overrode "
                "cancel, so the base class refuses and the state stays the same."
            ),
            reveal=Reveal.TRACE,
            trace_upto=4,
            teaches=("refuse-by-default",),
        ),
        StepSpec(
            title="Run it: deliver moves to the next state",
            role=StepRole.CLIENT,
            explanation=(
                "Deliver is allowed: Shipped returns a new Delivered state, and the "
                "order switches to it. The order never decided anything itself."
            ),
            reveal=Reveal.TRACE,
            trace_upto=8,
            teaches=("who-transitions", "add-a-state"),
        ),
        StepSpec(
            title="Know when a switch is enough",
            role=StepRole.PITFALL,
            explanation=(
                "Five small classes replace four if-chains; for two states that never "
                "change, that is overkill. Strategy has the same shape, but the client "
                "picks a strategy, while states pick their successor. States without "
                "fields, like these, could be shared by every order."
            ),
            teaches=("overkill", "vs-strategy", "shared-states"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="order", label="order : Order", type_name="Order"),
            Actor(id="shipped", label="state : Shipped", type_name="Shipped"),
            Actor(id="delivered", label=": Delivered", type_name="Delivered"),
        ),
        messages=(
            MessageSpec("main", "order", "cancel()", at=("Shop.java", "order.cancel();")),
            MessageSpec(
                "order",
                "shipped",
                "cancel()",
                at=("Order.java", "state = state.cancel();"),
            ),
            MessageSpec(
                "shipped",
                "shipped",
                'refuse("cancel")',
                kind="self",
                note="not overridden: refused",
                at=("OrderState.java", 'return refuse("cancel");'),
            ),
            MessageSpec("shipped", "order", "this", kind="return", note="still shipped"),
            MessageSpec("main", "order", "deliver()", at=("Shop.java", "order.deliver();")),
            MessageSpec(
                "order",
                "shipped",
                "deliver()",
                at=("Order.java", "state = state.deliver();"),
            ),
            MessageSpec(
                "shipped",
                "delivered",
                "new Delivered()",
                kind="create",
                at=("Shipped.java", "return new Delivered();"),
            ),
            MessageSpec(
                "shipped",
                "order",
                "the Delivered state",
                kind="return",
                note="the order switches state",
            ),
        ),
    ),
    expected_output="cannot cancel when shipped\norder is delivered\n",
    reference_url="https://refactoring.guru/design-patterns/state",
    example_url="https://refactoring.guru/design-patterns/state/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), State, from p. 305 - the original formulation, "
        "including who defines the transitions.",
    ],
)
