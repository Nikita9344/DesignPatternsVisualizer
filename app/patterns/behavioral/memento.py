"""The Memento pattern, refactored into place one step at a time.

Facts are cross-checked against https://refactoring.guru/design-patterns/memento
and grounded in the Gang of Four's original formulation. The example domain (a
seller's product listing with undo) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

LISTING_HEAD = """\
public class Listing {

    private String title;
    private long priceCents;

    public Listing(String title, long priceCents) {
        this.title = title;
        this.priceCents = priceCents;
    }

    public void rename(String title) {
        this.title = title;
    }

    public void reprice(long priceCents) {
        if (priceCents <= 0) {
            throw new IllegalArgumentException("bad price");
        }
        this.priceCents = priceCents;
    }
"""

ACCESSORS = """
    // Added only so the history can save and restore us. Now
    // anyone can set any field and skip the rule in reprice().
    public String getTitle() {
        return title;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public long getPriceCents() {
        return priceCents;
    }

    public void setPriceCents(long priceCents) {
        this.priceCents = priceCents;
    }
"""

SNAPSHOT_METHODS = """
    // Only the listing knows what its state is, so only it
    // takes snapshots and reads them back.
    public ListingSnapshot save() {
        return new ListingSnapshot(title, priceCents);
    }

    public void restore(ListingSnapshot snapshot) {
        title = snapshot.title;
        priceCents = snapshot.priceCents;
    }
"""

NESTED_SNAPSHOT = """
    // Nested, with private fields: Java lets Listing read them,
    // and nothing else. The strictest option Java offers.
    public static final class Snapshot {
        private final String title;
        private final long priceCents;

        private Snapshot(String title, long priceCents) {
            this.title = title;
            this.priceCents = priceCents;
        }
    }

    public Snapshot save() {
        return new Snapshot(title, priceCents);
    }

    public void restore(Snapshot snapshot) {
        title = snapshot.title;
        priceCents = snapshot.priceCents;
    }
"""

LISTING_TAIL = """
    public String show() {
        return title + " at " + priceCents;
    }
}
"""

LISTING_PROBLEM = LISTING_HEAD + ACCESSORS + LISTING_TAIL
LISTING_SAVING = LISTING_HEAD + SNAPSHOT_METHODS + ACCESSORS + LISTING_TAIL
LISTING_NESTED = LISTING_HEAD + NESTED_SNAPSHOT + ACCESSORS + LISTING_TAIL
LISTING = LISTING_HEAD + SNAPSHOT_METHODS + LISTING_TAIL

HISTORY_PROBLEM = """\
public class EditorHistory {

    // Must know every field of Listing, and must change each
    // time Listing gains one.
    private String savedTitle;
    private long savedPrice;

    public void save(Listing listing) {
        savedTitle = listing.getTitle();
        savedPrice = listing.getPriceCents();
    }

    public void undo(Listing listing) {
        listing.setTitle(savedTitle);
        listing.setPriceCents(savedPrice);
    }
}
"""

SNAPSHOT = """\
public final class ListingSnapshot {

    // Package-private: Listing, in the same package, can read
    // them; a caretaker in another package cannot. Final: a
    // snapshot never changes once it is taken.
    final String title;
    final long priceCents;

    ListingSnapshot(String title, long priceCents) {
        this.title = title;
        this.priceCents = priceCents;
    }

    // All a caretaker may see: a label for an undo menu.
    public String label() {
        return "\\"" + title + "\\"";
    }
}
"""

HISTORY = """\
import java.util.ArrayDeque;
import java.util.Deque;

public class EditorHistory {

    private final Deque<ListingSnapshot> snapshots;

    public EditorHistory() {
        snapshots = new ArrayDeque<>();
    }

    // Stores snapshots and hands them back, but cannot look
    // inside one: it knows nothing about Listing's fields.
    public void save(Listing listing) {
        snapshots.push(listing.save());
    }

    public void undo(Listing listing) {
        listing.restore(snapshots.pop());
    }

    public String lastSaved() {
        return snapshots.peek().label();
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        Listing listing = new Listing("Mug", 1200);
        EditorHistory history = new EditorHistory();

        history.save(listing);
        listing.rename("Big mug");
        listing.reprice(1500);
        System.out.println(listing.show());

        System.out.println("undo to " + history.lastSaved());
        history.undo(listing);
        System.out.println(listing.show());
    }
}
"""

MEMENTO = build_pattern(
    id="memento",
    name="Memento",
    category=Category.BEHAVIORAL,
    intent=(
        "Save and restore an object's state without exposing its internals: the "
        "object makes a snapshot that only it can read."
    ),
    when_to_use=[
        "You need undo, checkpoints, or a rollback when an operation fails.",
        "Saving state from outside would mean exposing fields or adding setters that "
        "bypass the object's own rules.",
    ],
    pitfalls=[
        "Snapshots cost memory; a caretaker must limit how many it keeps.",
        "Mutable state (lists, maps) must be copied into the snapshot, or later edits "
        "leak into it.",
        "Java has no 'friend' classes, so keeping a snapshot private relies on packages "
        "or nested classes.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="caretaker", title="Caretaker"),
        Lane(id="originator", title="Originator"),
    ],
    type_lanes={
        "Shop": "client",
        "EditorHistory": "caretaker",
        "Listing": "originator",
        "ListingSnapshot": "originator",
    },
    facts=[
        Fact(
            id="the-problem",
            text="Saving an object's state from outside forces it to expose its fields, "
            "and setters let anyone skip its rules.",
        ),
        Fact(
            id="originator-makes",
            text="Only the originator creates its snapshots, and only it reads them back.",
        ),
        Fact(
            id="immutable",
            text="A snapshot (memento) is immutable: taken once, never changed.",
        ),
        Fact(
            id="caretaker-opaque",
            text="The caretaker stores and returns snapshots but cannot read or change "
            "what is inside them. Keeping the history there also keeps the originator's "
            "own code simpler.",
        ),
        Fact(
            id="java-privacy",
            text="Java has no 'friend' access: a package-private snapshot or a nested "
            "class with private fields keeps others out.",
        ),
        Fact(
            id="copy-mutable",
            text="Mutable state must be copied into the snapshot, or later edits change "
            "the saved state too.",
        ),
        Fact(
            id="memory",
            text="Each snapshot costs memory, so caretakers should limit their history.",
        ),
        Fact(
            id="with-command",
            text="Command-based undo often stores mementos: the command saves one "
            "before it runs.",
        ),
    ],
    related=[
        Related(
            pattern_id="command",
            distinction="Command decides what to undo; a memento holds the state to go "
            "back to. They are often combined.",
        ),
        Related(
            pattern_id="prototype",
            distinction="For simple objects, a clone can stand in for a memento.",
        ),
        Related(
            pattern_id="iterator",
            distinction="A memento can capture the current iteration state so it can be "
            "rolled back.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: saving state from outside",
            role=StepRole.PITFALL,
            lane="originator",
            explanation=(
                "To let the history save a listing, the listing grew getters and "
                "setters for every field. The history now depends on all of them, and "
                "setPriceCents lets anyone skip the rule that a price must be positive."
            ),
            files={"Listing.java": LISTING_PROBLEM, "EditorHistory.java": HISTORY_PROBLEM},
            teaches=("the-problem",),
        ),
        StepSpec(
            title="The listing snapshots itself",
            role=StepRole.CREATION,
            lane="originator",
            explanation=(
                "The listing gains save and restore: it packs its own state into a "
                "snapshot, and later unpacks it. The getters and setters remain for "
                "now; the next step removes them. The walkthrough continues with a "
                "package-private snapshot class."
            ),
            options=(
                OptionSpec(
                    key="package",
                    title="Package-private snapshot",
                    explanation=(
                        "ListingSnapshot is its own class with package-private fields. "
                        "Listing shares its package and reads them; a caretaker kept in "
                        "another package sees only label(). The usual Java compromise."
                    ),
                    files={"Listing.java": LISTING_SAVING, "ListingSnapshot.java": SNAPSHOT},
                    recommended=True,
                ),
                OptionSpec(
                    key="nested",
                    title="Nested class, private fields",
                    explanation=(
                        "The snapshot lives inside Listing with private fields, which "
                        "only Listing can read. The strictest option in Java, at the "
                        "cost of a bigger Listing class."
                    ),
                    files={"Listing.java": LISTING_NESTED},
                ),
            ),
            teaches=("originator-makes", "immutable", "java-privacy"),
        ),
        StepSpec(
            title="A caretaker that cannot look inside",
            role=StepRole.CONNECTION,
            lane="caretaker",
            explanation=(
                "The history keeps a stack of snapshots and hands them back, knowing "
                "nothing of titles or prices. The getters and setters are deleted, so "
                "reprice() is again the only way to change a price."
            ),
            files={"Listing.java": LISTING, "EditorHistory.java": HISTORY},
            teaches=("caretaker-opaque",),
        ),
        StepSpec(
            title="Edit, then undo",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Save the listing, rename it and raise its price, then undo. The history "
                "can name the snapshot it will restore, but not read its price."
            ),
            files={"Shop.java": SHOP},
            teaches=("caretaker-opaque",),
        ),
        StepSpec(
            title="Run it: the listing packs its own state",
            role=StepRole.CLIENT,
            lane="originator",
            explanation=(
                "The history asks the listing to save itself. The listing creates the "
                "snapshot; the history just receives a sealed object."
            ),
            reveal=Reveal.TRACE,
            trace_upto=4,
            teaches=("originator-makes",),
        ),
        StepSpec(
            title="Run it: undo hands the snapshot back",
            role=StepRole.CLIENT,
            lane="caretaker",
            explanation=(
                "Undo pops the snapshot and gives it to the listing, which reads it and "
                "restores its title and price."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("caretaker-opaque", "originator-makes"),
        ),
        StepSpec(
            title="Know what snapshots cost",
            role=StepRole.PITFALL,
            lane="caretaker",
            explanation=(
                "Every snapshot takes memory, so a real history caps its size. A "
                "listing with a list of photos would have to copy that list into the "
                "snapshot. And a Command-based undo would typically store mementos like "
                "these."
            ),
            teaches=("memory", "copy-mutable", "with-command"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="history", label="history : EditorHistory", type_name="EditorHistory"),
            Actor(id="listing", label="listing : Listing", type_name="Listing"),
            Actor(id="snapshot", label=": ListingSnapshot", type_name="ListingSnapshot"),
        ),
        messages=(
            MessageSpec(
                "main",
                "history",
                "save(listing)",
                at=("Shop.java", "history.save(listing);"),
            ),
            MessageSpec(
                "history",
                "listing",
                "save()",
                at=("EditorHistory.java", "snapshots.push(listing.save());"),
            ),
            MessageSpec(
                "listing",
                "snapshot",
                "new ListingSnapshot(title, price)",
                kind="create",
                at=("Listing.java", "return new ListingSnapshot(title, priceCents);"),
            ),
            MessageSpec(
                "listing",
                "history",
                "the snapshot",
                kind="return",
                note="sealed: the history cannot read it",
            ),
            MessageSpec(
                "main",
                "history",
                "undo(listing)",
                note="after the edits",
                at=("Shop.java", "history.undo(listing);"),
            ),
            MessageSpec(
                "history",
                "listing",
                "restore(snapshot)",
                at=("EditorHistory.java", "listing.restore(snapshots.pop());"),
            ),
        ),
    ),
    expected_output='Big mug at 1500\nundo to "Mug"\nMug at 1200\n',
    reference_url="https://refactoring.guru/design-patterns/memento",
    example_url="https://refactoring.guru/design-patterns/memento/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Memento, from p. 283 - the original "
        "formulation, with narrow and wide interfaces to the memento.",
    ],
)
