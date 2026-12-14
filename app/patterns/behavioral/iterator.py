"""The Iterator pattern, refactored into place one step at a time.

Facts are cross-checked against
https://refactoring.guru/design-patterns/iterator and grounded in the Gang of
Four's original formulation. The example domain (a catalogue that keeps products
on shelves) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Lane, Related, Reveal, StepRole

CATALOGUE_PROBLEM = """\
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Catalogue {

    // Products are kept on shelves: one list per category.
    private final Map<String, List<String>> shelves;

    public Catalogue() {
        shelves = new TreeMap<>();
    }

    public void stock(String shelf, String product) {
        shelves.computeIfAbsent(shelf, s -> new ArrayList<>())
            .add(product);
    }

    // Leaks the storage: callers now depend on a map of lists,
    // and can even change it behind the catalogue's back.
    public Map<String, List<String>> shelves() {
        return shelves;
    }
}
"""

CATALOGUE_COLLECTION = CATALOGUE_PROBLEM.replace(
    "public class Catalogue {", "public class Catalogue implements ProductCollection {"
).replace(
    """    // Leaks the storage""",
    """    // Each call makes a fresh iterator with its own position.
    @Override
    public ProductIterator iterator() {
        return new ShelfIterator(shelves.values());
    }

    // Leaks the storage""",
)

CATALOGUE = CATALOGUE_COLLECTION.replace(
    """
    // Leaks the storage: callers now depend on a map of lists,
    // and can even change it behind the catalogue's back.
    public Map<String, List<String>> shelves() {
        return shelves;
    }
""",
    "",
)

CATALOGUE_INTERNAL = CATALOGUE.replace(
    "import java.util.TreeMap;",
    "import java.util.TreeMap;\nimport java.util.function.Consumer;",
).replace(
    """        return new ShelfIterator(shelves.values());
    }
""",
    """        return new ShelfIterator(shelves.values());
    }

    // The catalogue runs the loop and calls back per product.
    public void forEach(Consumer<String> action) {
        ProductIterator it = iterator();
        while (it.hasNext()) {
            action.accept(it.next());
        }
    }
""",
)

SITEMAP_PROBLEM = """\
import java.util.List;

public class Sitemap {

    // Two nested loops, written against the catalogue's
    // storage. If shelves become a tree or a database table,
    // this breaks, and so does every loop like it.
    public String list(Catalogue catalogue) {
        StringBuilder out = new StringBuilder();
        for (List<String> shelf : catalogue.shelves().values()) {
            for (String product : shelf) {
                out.append(product).append(' ');
            }
        }
        return out.toString().trim();
    }
}
"""

SITEMAP = """\
public class Sitemap {

    // Knows only the two interfaces: no shelves, no maps.
    public String list(ProductCollection products) {
        StringBuilder out = new StringBuilder();
        ProductIterator it = products.iterator();
        while (it.hasNext()) {
            out.append(it.next()).append(' ');
        }
        return out.toString().trim();
    }
}
"""

SITEMAP_INTERNAL = """\
public class Sitemap {

    // Hands the catalogue a callback. Short, but the sitemap
    // can no longer pause, stop early or walk two at once.
    public String list(Catalogue catalogue) {
        StringBuilder out = new StringBuilder();
        catalogue.forEach(p -> out.append(p).append(' '));
        return out.toString().trim();
    }
}
"""

PRODUCT_ITERATOR = """\
public interface ProductIterator {

    boolean hasNext();

    String next();
}
"""

SHELF_ITERATOR = """\
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.NoSuchElementException;

public class ShelfIterator implements ProductIterator {

    private final List<List<String>> shelves;
    private int shelf;
    private int position;

    public ShelfIterator(Collection<List<String>> shelves) {
        this.shelves = new ArrayList<>(shelves);
    }

    // Only the iterator knows the storage is a list of lists.
    // It skips empty shelves and keeps its own place.
    @Override
    public boolean hasNext() {
        while (shelf < shelves.size()
                && position >= shelves.get(shelf).size()) {
            shelf++;
            position = 0;
        }
        return shelf < shelves.size();
    }

    @Override
    public String next() {
        if (!hasNext()) {
            throw new NoSuchElementException();
        }
        return shelves.get(shelf).get(position++);
    }
}
"""

PRODUCT_COLLECTION = """\
public interface ProductCollection {

    ProductIterator iterator();
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        Catalogue catalogue = new Catalogue();
        catalogue.stock("mugs", "MUG-1");
        catalogue.stock("tea", "TEA-2");
        catalogue.stock("mugs", "MUG-2");
        catalogue.stock("tea", "TEA-9");
        System.out.println(new Sitemap().list(catalogue));

        // Two iterators over one catalogue, each with its own
        // place: a has moved on, b is still at the start.
        ProductIterator a = catalogue.iterator();
        ProductIterator b = catalogue.iterator();
        a.next();
        System.out.println(a.next() + " / " + b.next());
    }
}
"""

ITERATOR = build_pattern(
    id="iterator",
    name="Iterator",
    category=Category.BEHAVIORAL,
    intent=(
        "Walk through the elements of a collection one by one without exposing how "
        "the collection stores them."
    ),
    when_to_use=[
        "A collection has a non-trivial structure (nested lists, a tree, pages from a "
        "database) that clients should not depend on.",
        "Clients need the same loop to work over different kinds of collection.",
        "Several traversals must run at the same time, or a collection needs more than "
        "one way to be walked.",
        "Traversal code is bulky and repeated, and it blurs the business logic around it.",
    ],
    pitfalls=[
        "For a plain list, a hand-written iterator is overkill: use the language's own.",
        "Changing a collection while iterating it can break the iteration; decide "
        "whether iterators fail fast or work on a copy.",
        "An external iterator through an interface can be slower than direct access to "
        "a specialised structure.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="collections", title="Collections"),
        Lane(id="iterators", title="Iterators"),
    ],
    type_lanes={
        "Sitemap": "client",
        "Shop": "client",
        "Catalogue": "collections",
        "ProductCollection": "collections",
    },
    facts=[
        Fact(
            id="the-problem",
            text="Loops written against a collection's storage break when the storage "
            "changes, and exposing the storage lets callers corrupt it.",
        ),
        Fact(
            id="traversal-interface",
            text="An iterator offers just 'is there another?' and 'give me the next', "
            "hiding how the elements are stored.",
        ),
        Fact(
            id="own-position",
            text="Each iterator keeps its own position, so several traversals of one "
            "collection can run at the same time, and one can be paused and continued "
            "later.",
        ),
        Fact(
            id="collection-creates",
            text="The collection creates the iterator that matches its structure: "
            "iterator() is a factory method.",
        ),
        Fact(
            id="client-independence",
            text="Clients depend only on the two interfaces, so the same loop works over "
            "any collection.",
        ),
        Fact(
            id="internal-vs-external",
            text="With an external iterator the client drives the loop; with an internal "
            "one (forEach) the collection does, which is simpler but less flexible.",
        ),
        Fact(
            id="java-builtin",
            text="In Java, implementing java.util.Iterator and Iterable gives for-each "
            "loops for free; that is this pattern, built in.",
        ),
        Fact(
            id="costs",
            text="A hand-written iterator is overkill for simple lists, and modifying a "
            "collection mid-iteration needs a policy (Java's fail fast).",
        ),
    ],
    related=[
        Related(
            pattern_id="composite",
            distinction="Iterators are a common way to walk a composite tree without "
            "knowing its shape.",
        ),
        Related(
            pattern_id="factory-method",
            distinction="iterator() is a factory method: each collection creates the "
            "iterator that matches it.",
        ),
        Related(
            pattern_id="visitor",
            distinction="An iterator walks a structure; a visitor is an operation run on "
            "each element. They are often used together.",
        ),
        Related(
            pattern_id="memento",
            distinction="A memento can capture the iteration state so it can be rolled back.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: loops that know the storage",
            role=StepRole.PITFALL,
            lane="collections",
            explanation=(
                "The catalogue hands out its storage, a map of lists, and the sitemap "
                "walks it with two nested loops. Every caller now depends on that "
                "storage, and can change it behind the catalogue's back."
            ),
            files={"Catalogue.java": CATALOGUE_PROBLEM, "Sitemap.java": SITEMAP_PROBLEM},
            teaches=("the-problem",),
        ),
        StepSpec(
            title="A minimal way to walk",
            role=StepRole.DECLARATION,
            lane="iterators",
            explanation=(
                "Walking needs only two questions: is there another product, and which "
                "is it? ProductIterator asks exactly those, and says nothing about "
                "shelves or maps."
            ),
            files={"ProductIterator.java": PRODUCT_ITERATOR},
            teaches=("traversal-interface",),
        ),
        StepSpec(
            title="An iterator that knows the shelves",
            role=StepRole.IMPLEMENTATION,
            lane="iterators",
            explanation=(
                "ShelfIterator is the only code that knows products sit in a list of "
                "lists. It skips empty shelves and keeps its own position, so two of "
                "them can walk the same catalogue at once."
            ),
            files={"ShelfIterator.java": SHELF_ITERATOR},
            teaches=("own-position",),
        ),
        StepSpec(
            title="The collection hands out iterators",
            role=StepRole.CREATION,
            lane="collections",
            explanation=(
                "Any ProductCollection can make an iterator for itself; the catalogue "
                "makes a ShelfIterator. The leaky shelves() accessor is still there, "
                "because the sitemap still uses it."
            ),
            files={
                "ProductCollection.java": PRODUCT_COLLECTION,
                "Catalogue.java": CATALOGUE_COLLECTION,
            },
            teaches=("collection-creates",),
        ),
        StepSpec(
            title="Walk without seeing the storage",
            role=StepRole.CONNECTION,
            lane="client",
            explanation=(
                "The sitemap stops reaching into the shelves, and the leaky accessor is "
                "deleted. The walkthrough continues with an external iterator, where "
                "the client drives the loop."
            ),
            options=(
                OptionSpec(
                    key="external",
                    title="External: the client drives",
                    explanation=(
                        "The sitemap asks for an iterator and pulls products one at a "
                        "time. It could stop early, pause, or walk two collections side "
                        "by side. It accepts any ProductCollection."
                    ),
                    files={"Catalogue.java": CATALOGUE, "Sitemap.java": SITEMAP},
                    recommended=True,
                ),
                OptionSpec(
                    key="internal",
                    title="Internal: the collection drives",
                    explanation=(
                        "The catalogue runs the loop and calls back for each product. "
                        "Shorter to use, but the caller gives up control of the pace. "
                        "Java's forEach works this way."
                    ),
                    files={
                        "Catalogue.java": CATALOGUE_INTERNAL,
                        "Sitemap.java": SITEMAP_INTERNAL,
                    },
                ),
            ),
            teaches=("client-independence", "internal-vs-external"),
        ),
        StepSpec(
            title="List the catalogue, twice at once",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "The sitemap lists every product, shelf by shelf. Then two iterators "
                "walk the same catalogue independently: one has moved on to MUG-2 while "
                "the other is still at MUG-1."
            ),
            files={"Shop.java": SHOP},
            teaches=("own-position",),
        ),
        StepSpec(
            title="Run it: the collection makes the iterator",
            role=StepRole.CLIENT,
            lane="collections",
            explanation=(
                "The sitemap asks the collection for an iterator. Only the catalogue "
                "knows to build a ShelfIterator over its shelves."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("collection-creates",),
        ),
        StepSpec(
            title="Run it: pull one product at a time",
            role=StepRole.CLIENT,
            lane="iterators",
            explanation=(
                "The sitemap loops on hasNext and next. Moving from the mugs shelf to "
                "the tea shelf happens inside the iterator; the sitemap never notices."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("traversal-interface", "client-independence"),
        ),
        StepSpec(
            title="Know when Java already did it",
            role=StepRole.PITFALL,
            lane="iterators",
            explanation=(
                "Java builds this pattern in: implement Iterator and Iterable and "
                "for-each loops work. For a plain list a custom iterator is overkill. "
                "And decide what happens when the collection changes mid-walk: Java's "
                "own iterators fail fast."
            ),
            teaches=("java-builtin", "costs"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="sitemap", label=": Sitemap", type_name="Sitemap"),
            Actor(id="catalogue", label="catalogue : Catalogue", type_name="Catalogue"),
            Actor(id="it", label="it : ShelfIterator", type_name="ShelfIterator"),
        ),
        messages=(
            MessageSpec(
                "sitemap",
                "catalogue",
                "iterator()",
                at=("Sitemap.java", "ProductIterator it = products.iterator();"),
            ),
            MessageSpec(
                "catalogue",
                "it",
                "new ShelfIterator(shelves)",
                kind="create",
                at=("Catalogue.java", "return new ShelfIterator(shelves.values());"),
            ),
            MessageSpec("catalogue", "sitemap", "it", kind="return"),
            MessageSpec(
                "sitemap",
                "it",
                "hasNext()",
                at=("Sitemap.java", "while (it.hasNext()) {"),
            ),
            MessageSpec(
                "sitemap",
                "it",
                "next()",
                at=("Sitemap.java", "out.append(it.next())"),
            ),
            MessageSpec("it", "sitemap", '"MUG-1", then the rest', kind="return"),
        ),
        fragments=(Fragment(kind="loop", label="while hasNext()", first=3, last=5),),
    ),
    expected_output="MUG-1 MUG-2 TEA-2 TEA-9\nMUG-2 / MUG-1\n",
    reference_url="https://refactoring.guru/design-patterns/iterator",
    example_url="https://refactoring.guru/design-patterns/iterator/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Iterator, from p. 257 - the original "
        "formulation, including internal versus external iterators.",
    ],
)
