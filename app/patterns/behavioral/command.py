"""The Command pattern, refactored into place one step at a time.

Facts are cross-checked against https://refactoring.guru/design-patterns/command
and grounded in the Gang of Four's original formulation. The example domain
(shopping- cart edits that can be undone) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

CART = """\
import java.util.Map;
import java.util.TreeMap;

public class Cart {

    private final Map<String, Integer> items = new TreeMap<>();

    public void add(String sku, int quantity) {
        items.merge(sku, quantity, Integer::sum);
    }

    public void remove(String sku, int quantity) {
        int left = items.getOrDefault(sku, 0) - quantity;
        if (left > 0) {
            items.put(sku, left);
        } else {
            items.remove(sku);
        }
    }

    public void clear() {
        items.clear();
    }

    public String contents() {
        return items.toString();
    }
}
"""

CART_WITH_BACKUP = CART.replace(
    """    public String contents() {""",
    """    public Map<String, Integer> copy() {
        return new TreeMap<>(items);
    }

    public void restore(Map<String, Integer> saved) {
        items.clear();
        items.putAll(saved);
    }

    public String contents() {""",
)

PAGE_PROBLEM = """\
public class CartPage {

    private final Cart cart = new Cart();

    // Each button calls the cart directly. Nothing records what
    // was done, so there is nothing to undo, queue or log.
    public void onAddClicked(String sku) {
        cart.add(sku, 1);
    }

    public void onClearClicked() {
        cart.clear();
    }

    public String contents() {
        return cart.contents();
    }
}
"""

CART_COMMAND = """\
public interface CartCommand {

    void execute();

    void undo();
}
"""

ADD_INVERSE = """\
public class AddItem implements CartCommand {

    private final Cart cart;
    private final String sku;
    private final int quantity;

    public AddItem(Cart cart, String sku, int quantity) {
        this.cart = cart;
        this.sku = sku;
        this.quantity = quantity;
    }

    @Override
    public void execute() {
        cart.add(sku, quantity);
    }

    // Adding has an exact opposite, so undo needs no backup.
    @Override
    public void undo() {
        cart.remove(sku, quantity);
    }
}
"""

ADD_BACKUP = """\
import java.util.Map;

public class AddItem implements CartCommand {

    private final Cart cart;
    private final String sku;
    private final int quantity;
    private Map<String, Integer> backup;

    public AddItem(Cart cart, String sku, int quantity) {
        this.cart = cart;
        this.sku = sku;
        this.quantity = quantity;
    }

    @Override
    public void execute() {
        backup = cart.copy();
        cart.add(sku, quantity);
    }

    // Simple and always right, but every command in the history
    // now holds a copy of the whole cart.
    @Override
    public void undo() {
        cart.restore(backup);
    }
}
"""

CLEAR_CART = """\
import java.util.Map;

public class ClearCart implements CartCommand {

    private final Cart cart;
    private Map<String, Integer> backup;

    public ClearCart(Cart cart) {
        this.cart = cart;
    }

    // Clearing has no opposite to calculate, so the command
    // keeps what it is about to destroy.
    @Override
    public void execute() {
        backup = cart.copy();
        cart.clear();
    }

    @Override
    public void undo() {
        cart.restore(backup);
    }
}
"""

CART_HISTORY = """\
import java.util.ArrayDeque;
import java.util.Deque;

public class CartHistory {

    private final Deque<CartCommand> done = new ArrayDeque<>();

    // Runs any command without knowing what it does, and keeps
    // it, so commands can be undone newest first.
    public void run(CartCommand command) {
        command.execute();
        done.push(command);
    }

    public void undo() {
        if (!done.isEmpty()) {
            done.pop().undo();
        }
    }
}
"""

PAGE = """\
public class CartPage {

    private final Cart cart = new Cart();
    private final CartHistory history = new CartHistory();

    // Buttons no longer touch the cart. Each click becomes an
    // object that can be run, kept and undone.
    public void onAddClicked(String sku) {
        history.run(new AddItem(cart, sku, 1));
    }

    public void onClearClicked() {
        history.run(new ClearCart(cart));
    }

    public void onUndoClicked() {
        history.undo();
    }

    public String contents() {
        return cart.contents();
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        CartPage page = new CartPage();
        page.onAddClicked("MUG-1");
        page.onAddClicked("MUG-1");
        page.onAddClicked("TEA-2");
        System.out.println(page.contents());

        page.onClearClicked();
        System.out.println(page.contents());

        page.onUndoClicked();
        System.out.println(page.contents());
        page.onUndoClicked();
        System.out.println(page.contents());
    }
}
"""

COMMAND = build_pattern(
    id="command",
    name="Command",
    category=Category.BEHAVIORAL,
    intent=(
        "Turn a request into an object, so it can be passed around, stored, queued, "
        "logged and undone."
    ),
    when_to_use=[
        "You need undo and redo.",
        "Operations should be queued, scheduled, logged or sent elsewhere to run.",
        "Several triggers (a button, a shortcut, a menu item) should run the same "
        "operation without each knowing how it works.",
    ],
    pitfalls=[
        "Every operation becomes a class, adding a layer between the sender and the "
        "object that does the work.",
        "Undo by backup costs memory for every command kept in the history.",
        "Undo by an inverse operation is only safe when the inverse is exact.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="invoker", title="Invoker"),
        Lane(id="commands", title="Commands"),
        Lane(id="receiver", title="Receiver"),
    ],
    type_lanes={
        "Cart": "receiver",
        "CartPage": "client",
        "Shop": "client",
        "CartHistory": "invoker",
    },
    facts=[
        Fact(
            id="the-problem",
            text="When senders call the receiver directly, nothing records what was "
            "done: there is nothing to undo, queue or log.",
        ),
        Fact(
            id="request-as-object",
            text="A command wraps one request in an object with an execute method, so "
            "it can be stored, passed on and run later.",
        ),
        Fact(
            id="knows-receiver",
            text="A concrete command holds its receiver and the arguments it needs; the "
            "receiver still does the real work.",
        ),
        Fact(
            id="undo-strategies",
            text="Undo either applies the exact opposite operation or restores a backup "
            "taken before execute.",
        ),
        Fact(
            id="invoker",
            text="The invoker runs commands through the interface, without knowing what "
            "any of them does.",
        ),
        Fact(
            id="history",
            text="A stack of executed commands gives multi-level undo, newest first.",
        ),
        Fact(
            id="sender-decoupled",
            text="Whatever reacts to a click only builds a command and hands it to an "
            "invoker; it never calls the receiver, so a button, a shortcut and a menu "
            "item can all trigger the same command.",
        ),
        Fact(
            id="more-uses",
            text="The same objects enable queues, scheduling, logging, remote execution "
            "and macros (commands made of commands).",
        ),
        Fact(
            id="costs",
            text="Each operation becomes a class, and backups for undo cost memory.",
        ),
    ],
    related=[
        Related(
            pattern_id="memento",
            distinction="A command that undoes by backup often stores a memento of its "
            "receiver's state.",
        ),
        Related(
            pattern_id="strategy",
            distinction="Both wrap behaviour in an object. A command is an operation to "
            "run (and undo) later; a strategy is one way of doing a job.",
        ),
        Related(
            pattern_id="chain-of-responsibility",
            distinction="Requests passed along a chain are often command objects.",
        ),
        Related(
            pattern_id="prototype",
            distinction="Cloning commands lets you keep copies of them in the history.",
        ),
        Related(
            pattern_id="visitor",
            distinction="A visitor can be seen as a powerful command: its objects run "
            "operations over many different classes.",
        ),
        Related(
            pattern_id="mediator",
            distinction="Command makes one-way links between senders and receivers; "
            "Mediator removes direct links and routes everything through one object.",
        ),
        Related(
            pattern_id="observer",
            distinction="Command wires a sender to a receiver; Observer lets receivers "
            "subscribe to and unsubscribe from a publisher at runtime.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: clicks act and are forgotten",
            role=StepRole.PITFALL,
            lane="client",
            explanation=(
                "The cart page calls the cart directly. That works until the shop wants "
                "an undo button: nothing remembers what each click did, or how to take "
                "it back."
            ),
            files={"Cart.java": CART, "CartPage.java": PAGE_PROBLEM},
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Turn a request into an object",
            role=StepRole.DECLARATION,
            lane="commands",
            explanation=(
                "A CartCommand is one request, as an object: something that can be run "
                "and taken back. Objects can be kept in a list, which a method call "
                "cannot."
            ),
            files={"CartCommand.java": CART_COMMAND},
            teaches=("request-as-object",),
        ),
        StepSpec(
            title="Commands that can undo themselves",
            role=StepRole.IMPLEMENTATION,
            lane="commands",
            explanation=(
                "Each command keeps the cart it acts on and its own arguments. The cart "
                "gains copy and restore so a command can back it up. The walkthrough "
                "continues with each command choosing its own way to undo."
            ),
            options=(
                OptionSpec(
                    key="inverse",
                    title="Inverse where possible, backup otherwise",
                    explanation=(
                        "Adding has an exact opposite (removing), so AddItem needs no "
                        "backup. Clearing has none, so ClearCart saves the items first. "
                        "Cheap, but each inverse must be exactly right."
                    ),
                    files={
                        "Cart.java": CART_WITH_BACKUP,
                        "AddItem.java": ADD_INVERSE,
                        "ClearCart.java": CLEAR_CART,
                    },
                    recommended=True,
                ),
                OptionSpec(
                    key="backup",
                    title="Always back up",
                    explanation=(
                        "Every command saves the whole cart before it runs. Undo is "
                        "always correct and easy to write, but the history holds one "
                        "full copy per command."
                    ),
                    files={
                        "Cart.java": CART_WITH_BACKUP,
                        "AddItem.java": ADD_BACKUP,
                        "ClearCart.java": CLEAR_CART,
                    },
                ),
            ),
            teaches=("knows-receiver", "undo-strategies"),
        ),
        StepSpec(
            title="An invoker that runs and remembers",
            role=StepRole.CONNECTION,
            lane="invoker",
            explanation=(
                "CartHistory runs any command through the interface and stacks it. Undo "
                "pops the newest one and asks it to undo itself."
            ),
            files={"CartHistory.java": CART_HISTORY},
            teaches=("invoker", "history"),
        ),
        StepSpec(
            title="Buttons only create commands",
            role=StepRole.CONNECTION,
            lane="client",
            explanation=(
                "The page turns each click into a command and hands it to the history. "
                "It no longer calls the cart itself, so a keyboard shortcut could send "
                "the very same command."
            ),
            files={"CartPage.java": PAGE},
            teaches=("sender-decoupled",),
        ),
        StepSpec(
            title="Click, clear, undo",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Add two mugs and a tea, clear the cart, then undo twice. The first undo "
                "brings everything back; the second takes away the tea, the last thing "
                "added."
            ),
            files={"Shop.java": SHOP},
            teaches=("history",),
        ),
        StepSpec(
            title="Run it: clearing goes through the history",
            role=StepRole.CLIENT,
            lane="invoker",
            explanation=(
                "The click creates a ClearCart and gives it to the history, which runs "
                "it. The command backs the cart up before it clears it."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("invoker", "knows-receiver"),
        ),
        StepSpec(
            title="Run it: undo restores the backup",
            role=StepRole.CLIENT,
            lane="invoker",
            explanation=(
                "Undo pops the newest command, the ClearCart, and it puts back the items "
                "it saved. The history never needed to know what clearing means."
            ),
            reveal=Reveal.TRACE,
            trace_upto=10,
            teaches=("undo-strategies", "history"),
        ),
        StepSpec(
            title="Know what else it buys, and costs",
            role=StepRole.PITFALL,
            lane="commands",
            explanation=(
                "Because requests are objects, the same design gives queues, scheduled "
                "jobs, audit logs and macros. The price: a class per operation, and "
                "memory for every backup kept for undo."
            ),
            teaches=("more-uses", "costs"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="page", label="page : CartPage", type_name="CartPage"),
            Actor(id="history", label="history : CartHistory", type_name="CartHistory"),
            Actor(id="clear", label=": ClearCart", type_name="ClearCart"),
            Actor(id="cart", label="cart : Cart", type_name="Cart"),
        ),
        messages=(
            MessageSpec(
                "main",
                "page",
                "onClearClicked()",
                at=("Shop.java", "page.onClearClicked();"),
            ),
            MessageSpec(
                "page",
                "clear",
                "new ClearCart(cart)",
                kind="create",
                at=("CartPage.java", "history.run(new ClearCart(cart));"),
            ),
            MessageSpec(
                "page",
                "history",
                "run(command)",
                at=("CartPage.java", "history.run(new ClearCart(cart));"),
            ),
            MessageSpec(
                "history",
                "clear",
                "execute()",
                at=("CartHistory.java", "command.execute();"),
            ),
            MessageSpec(
                "clear",
                "cart",
                "copy()",
                note="keep a backup",
                at=("ClearCart.java", "backup = cart.copy();"),
            ),
            MessageSpec(
                "clear",
                "cart",
                "clear()",
                at=("ClearCart.java", "cart.clear();"),
            ),
            MessageSpec("main", "page", "onUndoClicked()", note="first undo"),
            MessageSpec(
                "page",
                "history",
                "undo()",
                at=("CartPage.java", "history.undo();"),
            ),
            MessageSpec(
                "history",
                "clear",
                "undo()",
                note="newest command",
                at=("CartHistory.java", "done.pop().undo();"),
            ),
            MessageSpec(
                "clear",
                "cart",
                "restore(backup)",
                at=("ClearCart.java", "cart.restore(backup);"),
            ),
        ),
    ),
    expected_output=("{MUG-1=2, TEA-2=1}\n{}\n{MUG-1=2, TEA-2=1}\n{MUG-1=2}\n"),
    reference_url="https://refactoring.guru/design-patterns/command",
    example_url="https://refactoring.guru/design-patterns/command/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Command, from p. 233 - the original "
        "formulation, including undo, redo and macro commands.",
    ],
)
