"""The Prototype pattern, refactored into place one step at a time.

Content is cross-checked against https://refactoring.guru/design-patterns/prototype
and grounded in the Gang of Four's original formulation, with *Effective Java*
item 13 on why Java's built-in clone() is best avoided. The example domain
(store listings copied from ready-made presets) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Related, Reveal, StepRole

# ---------------------------------------------------------------------------
# The listing hierarchy, as it evolves
# ---------------------------------------------------------------------------

LISTING_PLAIN = """\
public abstract class Listing {

    private final String title;

    protected Listing(String title) {
        this.title = title;
    }

    public String title() {
        return title;
    }
}
"""

PHYSICAL_PLAIN = """\
public class PhysicalListing extends Listing {

    private final int grams;

    public PhysicalListing(String title, int grams) {
        super(title);
        this.grams = grams;
    }
}
"""

DIGITAL_PLAIN = """\
public class DigitalListing extends Listing {

    private final int megabytes;

    public DigitalListing(String title, int megabytes) {
        super(title);
        this.megabytes = megabytes;
    }
}
"""

LISTING_COPY_CONSTRUCTOR = """\
public abstract class Listing {

    private final String title;

    protected Listing(String title) {
        this.title = title;
    }

    // Copy constructor: subclasses call it with super(source).
    protected Listing(Listing source) {
        this.title = source.title;
    }

    public abstract Listing copy();

    public String title() {
        return title;
    }
}
"""

PHYSICAL_COPY_CONSTRUCTOR = """\
public class PhysicalListing extends Listing {

    private final int grams;

    public PhysicalListing(String title, int grams) {
        super(title);
        this.grams = grams;
    }

    private PhysicalListing(PhysicalListing source) {
        super(source);
        this.grams = source.grams;
    }

    @Override
    public PhysicalListing copy() {
        return new PhysicalListing(this);
    }
}
"""

DIGITAL_COPY_CONSTRUCTOR = """\
public class DigitalListing extends Listing {

    private final int megabytes;

    public DigitalListing(String title, int megabytes) {
        super(title);
        this.megabytes = megabytes;
    }

    private DigitalListing(DigitalListing source) {
        super(source);
        this.megabytes = source.megabytes;
    }

    @Override
    public DigitalListing copy() {
        return new DigitalListing(this);
    }
}
"""

LISTING_COPY_METHOD = """\
public abstract class Listing {

    private final String title;

    protected Listing(String title) {
        this.title = title;
    }

    public abstract Listing copy();

    public String title() {
        return title;
    }
}
"""

PHYSICAL_COPY_METHOD = """\
public class PhysicalListing extends Listing {

    private final int grams;

    public PhysicalListing(String title, int grams) {
        super(title);
        this.grams = grams;
    }

    @Override
    public PhysicalListing copy() {
        // Copying happens here instead of in a constructor.
        return new PhysicalListing(title(), grams);
    }
}
"""

DIGITAL_COPY_METHOD = """\
public class DigitalListing extends Listing {

    private final int megabytes;

    public DigitalListing(String title, int megabytes) {
        super(title);
        this.megabytes = megabytes;
    }

    @Override
    public DigitalListing copy() {
        // Copying happens here instead of in a constructor.
        return new DigitalListing(title(), megabytes);
    }
}
"""


def listing_with_tags(copy_tags: str, comment: str) -> str:
    """The listing once it has mutable state; only the tag copy differs."""
    return f"""\
import java.util.ArrayList;
import java.util.List;

public abstract class Listing {{

    private String title;
    private final List<String> tags;

    protected Listing(String title) {{
        this.title = title;
        this.tags = new ArrayList<>();
    }}

    // Copy constructor: subclasses call it with super(source).
    // {comment}
    protected Listing(Listing source) {{
        this.title = source.title;
        this.tags = {copy_tags};
    }}

    public abstract Listing copy();

    public void rename(String title) {{
        this.title = title;
    }}

    public void tag(String tag) {{
        tags.add(tag);
    }}

    public String describe() {{
        return title + " " + tags;
    }}
}}
"""


LISTING_DEEP = listing_with_tags(
    "new ArrayList<>(source.tags)", "A fresh list: the copy shares no mutable state."
)
LISTING_SHALLOW = listing_with_tags(
    "source.tags", "Shallow: the copy and the original share ONE list."
)

PHYSICAL = """\
public class PhysicalListing extends Listing {

    private final int grams;

    public PhysicalListing(String title, int grams) {
        super(title);
        this.grams = grams;
    }

    private PhysicalListing(PhysicalListing source) {
        super(source);
        this.grams = source.grams;
    }

    @Override
    public PhysicalListing copy() {
        return new PhysicalListing(this);
    }

    @Override
    public String describe() {
        return super.describe() + ", " + grams + " g";
    }
}
"""

DIGITAL = """\
public class DigitalListing extends Listing {

    private final int megabytes;

    public DigitalListing(String title, int megabytes) {
        super(title);
        this.megabytes = megabytes;
    }

    private DigitalListing(DigitalListing source) {
        super(source);
        this.megabytes = source.megabytes;
    }

    @Override
    public DigitalListing copy() {
        return new DigitalListing(this);
    }

    @Override
    public String describe() {
        return super.describe() + ", " + megabytes + " MB";
    }
}
"""

REGISTRY = """\
import java.util.HashMap;
import java.util.Map;

public class ListingRegistry {

    private final Map<String, Listing> presets = new HashMap<>();

    public void register(String name, Listing preset) {
        presets.put(name, preset);
    }

    // Hands out copies; the presets themselves never leave.
    public Listing create(String name) {
        return presets.get(name).copy();
    }
}
"""

# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

CATALOGUE_PROBLEM = """\
public class Catalogue {

    // Copying from outside: this code must know every
    // concrete class, and the private weight and size are
    // out of reach, so the copies silently lose them.
    Listing duplicate(Listing original) {
        if (original instanceof PhysicalListing) {
            return new PhysicalListing(original.title(), 0);
        }
        return new DigitalListing(original.title(), 0);
    }
}
"""

CATALOGUE_COPYING = """\
public class Catalogue {

    // No instanceof, no concrete class names, nothing lost:
    // each listing copies itself.
    Listing duplicate(Listing original) {
        return original.copy();
    }
}
"""

CATALOGUE = """\
public class Catalogue {

    Listing duplicate(Listing original) {
        return original.copy();
    }

    public static void main(String[] args) {
        ListingRegistry registry = new ListingRegistry();
        Listing tshirt = new PhysicalListing("T-shirt", 180);
        tshirt.tag("cotton");
        registry.register("tshirt", tshirt);
        Listing ebook = new DigitalListing("E-book", 12);
        registry.register("ebook", ebook);

        Listing red = registry.create("tshirt");
        red.rename("Red T-shirt");
        red.tag("red");

        System.out.println(red.describe());
        System.out.println(tshirt.describe());
        System.out.println(registry.create("ebook").describe());
    }
}
"""

PROTOTYPE = build_pattern(
    id="prototype",
    name="Prototype",
    category=Category.CREATIONAL,
    intent=(
        "Create new objects by copying an existing, configured one, without depending "
        "on its concrete class."
    ),
    when_to_use=[
        "Code must copy objects it only knows through a base class or interface, such "
        "as objects handed over by a library.",
        "Many subclasses would differ only in their initial values; ready-made "
        "prototypes can replace them.",
        "Building an object from scratch is expensive or fiddly, and copying a "
        "configured one is simpler.",
    ],
    pitfalls=[
        "A shallow copy shares mutable state with the original: change one and you "
        "change both.",
        "Forgetting to override copy() in one subclass quietly produces copies of the "
        "wrong type.",
        "Circular references make copying genuinely hard. Be explicit about what a copy "
        "owns and what it shares.",
        "Java's Cloneable and Object.clone() look like the obvious tool and are best avoided.",
    ],
    facts=[
        Fact(
            id="the-problem",
            text="Copying an object from outside means knowing its concrete class, and "
            "its private fields are out of reach.",
        ),
        Fact(
            id="copies-itself",
            text="The object copies itself, so callers need only the base type to get "
            "an exact copy.",
        ),
        Fact(
            id="copy-constructor",
            text="A copy constructor, with each subclass calling `super(source)`, keeps "
            "copying next to the fields being copied.",
        ),
        Fact(
            id="override-everywhere",
            text="Every concrete class must override copy(); otherwise copies come back "
            "as the parent's type.",
        ),
        Fact(
            id="deep-copy",
            text="Mutable fields such as lists must be copied too. A shallow copy shares "
            "them with the original.",
        ),
        Fact(
            id="registry",
            text="A registry of ready-made prototypes hands out copies by name, instead "
            "of callers building and configuring.",
        ),
        Fact(
            id="presets-not-subclasses",
            text="Configured presets can replace subclasses that would differ only in "
            "their initial values.",
        ),
        Fact(
            id="avoid-cloneable",
            text="Java's built-in Cloneable and Object.clone() are fragile; copy "
            "constructors or copy methods are safer.",
        ),
        Fact(
            id="circular-references",
            text="Objects with circular references are hard to copy correctly; decide "
            "what a copy should share.",
        ),
    ],
    related=[
        Related(
            pattern_id="factory-method",
            distinction="Factory Method creates through subclasses of a creator. "
            "Prototype creates by copying, with no creator hierarchy at all.",
        ),
        Related(
            pattern_id="abstract-factory",
            distinction="An abstract factory can keep prototypes and copy them instead "
            "of calling constructors.",
        ),
        Related(
            pattern_id="memento",
            distinction="For simple objects without external links, a copy can serve as "
            "a cheaper memento.",
        ),
        Related(
            pattern_id="composite",
            distinction="Copying large Composite or Decorator structures is a natural "
            "fit for Prototype.",
        ),
        Related(
            pattern_id="command",
            distinction="Cloning commands lets you keep copies of them in a history, "
            "which helps when implementing undo.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: copying from outside",
            role=StepRole.PITFALL,
            explanation=(
                "Catalogue wants a duplicate of a listing it only knows as Listing. It "
                "has to test for every concrete class, and it cannot read their private "
                "fields, so the copies come out with a weight and a size of zero. Every "
                "new kind of listing breaks it again."
            ),
            files={
                "Listing.java": LISTING_PLAIN,
                "PhysicalListing.java": PHYSICAL_PLAIN,
                "DigitalListing.java": DIGITAL_PLAIN,
                "Catalogue.java": CATALOGUE_PROBLEM,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Let each listing copy itself",
            role=StepRole.DECLARATION,
            explanation=(
                "Declare copy() on the base class and have every concrete class "
                "implement it. Code inside a class can read its own private fields, so "
                "the copy is exact, and Catalogue no longer names any concrete class. "
                "The walkthrough continues with copy constructors."
            ),
            options=(
                OptionSpec(
                    key="copy-constructor",
                    title="Copy constructor",
                    explanation=(
                        "Each class gets a constructor that takes an object of its own "
                        "type and calls `super(source)` first, so every level copies its "
                        "own fields. copy() is then one line."
                    ),
                    files={
                        "Listing.java": LISTING_COPY_CONSTRUCTOR,
                        "PhysicalListing.java": PHYSICAL_COPY_CONSTRUCTOR,
                        "DigitalListing.java": DIGITAL_COPY_CONSTRUCTOR,
                        "Catalogue.java": CATALOGUE_COPYING,
                    },
                    recommended=True,
                ),
                OptionSpec(
                    key="copy-method",
                    title="Copy inside copy()",
                    explanation=(
                        "copy() can rebuild the object through its ordinary constructor "
                        "instead. It works here, but the base class cannot help, and "
                        "every subclass must know every field above it."
                    ),
                    files={
                        "Listing.java": LISTING_COPY_METHOD,
                        "PhysicalListing.java": PHYSICAL_COPY_METHOD,
                        "DigitalListing.java": DIGITAL_COPY_METHOD,
                        "Catalogue.java": CATALOGUE_COPYING,
                    },
                ),
            ),
            teaches=("copies-itself", "copy-constructor", "override-everywhere"),
        ),
        StepSpec(
            title="Copy mutable state too",
            role=StepRole.PROTECTION,
            explanation=(
                "Listings gain a list of tags. Copying the reference to that list would "
                "make the copy and the original share it, so tagging one would tag both. "
                "Compare the two tabs: the difference is one line."
            ),
            options=(
                OptionSpec(
                    key="deep",
                    title="Deep copy",
                    explanation=(
                        "The copy constructor makes a new list with the same tags. From "
                        "then on, the copy and the original change independently."
                    ),
                    files={
                        "Listing.java": LISTING_DEEP,
                        "PhysicalListing.java": PHYSICAL,
                        "DigitalListing.java": DIGITAL,
                    },
                    recommended=True,
                ),
                OptionSpec(
                    key="shallow",
                    title="Shallow copy (the bug)",
                    explanation=(
                        "This compiles and looks right, but the copy holds the very same "
                        "list. Run with it and the T-shirt preset would end up tagged "
                        "red, along with every listing copied from it."
                    ),
                    files={
                        "Listing.java": LISTING_SHALLOW,
                        "PhysicalListing.java": PHYSICAL,
                        "DigitalListing.java": DIGITAL,
                    },
                ),
            ),
            teaches=("deep-copy",),
        ),
        StepSpec(
            title="Keep ready-made prototypes in a registry",
            role=StepRole.CONNECTION,
            explanation=(
                "A registry holds configured listings by name and hands out copies, "
                "never the originals. A preset like this can replace a subclass that "
                "would only have differed in its starting values."
            ),
            files={"ListingRegistry.java": REGISTRY},
            teaches=("registry", "presets-not-subclasses"),
        ),
        StepSpec(
            title="Customise copies, not presets",
            role=StepRole.CLIENT,
            explanation=(
                "Register a configured T-shirt and an e-book once, then ask for copies "
                "and change them freely. main never needs to know which concrete class "
                "it got back."
            ),
            files={"Catalogue.java": CATALOGUE},
            teaches=("presets-not-subclasses", "copies-itself"),
        ),
        StepSpec(
            title="Run it: the registry hands out a copy",
            role=StepRole.CLIENT,
            explanation=(
                "The registry asks the stored T-shirt to copy itself. PhysicalListing's "
                "copy constructor runs, and its `super(source)` call copies the title "
                "and a fresh tag list."
            ),
            reveal=Reveal.TRACE,
            trace_upto=5,
            teaches=("copy-constructor",),
        ),
        StepSpec(
            title="Run it: the preset is untouched",
            role=StepRole.CLIENT,
            explanation=(
                "Tagging the copy red leaves the preset alone. The program prints "
                "`T-shirt [cotton], 180 g` for the original, which is the deep copy "
                "doing its job."
            ),
            reveal=Reveal.TRACE,
            trace_upto=7,
            teaches=("deep-copy",),
        ),
        StepSpec(
            title="Know the sharp edges",
            role=StepRole.PITFALL,
            explanation=(
                "Java ships Cloneable and Object.clone() for this, and they are widely "
                "considered broken, which is why this walkthrough uses its own copy(). "
                "Every subclass must override it, and objects that point back at each "
                "other need a deliberate decision about what a copy shares."
            ),
            teaches=("avoid-cloneable", "circular-references", "override-everywhere"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Catalogue"),
            Actor(
                id="registry", label="registry : ListingRegistry", type_name="ListingRegistry"
            ),
            Actor(id="preset", label="tshirt : PhysicalListing", type_name="PhysicalListing"),
            Actor(id="copy", label="red : PhysicalListing", type_name="PhysicalListing"),
        ),
        messages=(
            MessageSpec(
                "main",
                "registry",
                'create("tshirt")',
                at=("Catalogue.java", 'Listing red = registry.create("tshirt");'),
            ),
            MessageSpec(
                "registry",
                "preset",
                "copy()",
                at=("ListingRegistry.java", "return presets.get(name).copy();"),
            ),
            MessageSpec(
                "preset",
                "copy",
                "new PhysicalListing(this)",
                kind="create",
                at=("PhysicalListing.java", "return new PhysicalListing(this);"),
            ),
            MessageSpec(
                "copy",
                "copy",
                "super(source)",
                kind="self",
                note="copies the title and a fresh tag list",
                at=("PhysicalListing.java", "super(source);"),
            ),
            MessageSpec(
                "registry",
                "main",
                "the copy",
                kind="return",
                note="the preset itself never leaves",
            ),
            MessageSpec(
                "main",
                "copy",
                'tag("red")',
                at=("Catalogue.java", 'red.tag("red");'),
            ),
            MessageSpec(
                "main",
                "preset",
                "describe()",
                note="still T-shirt [cotton]",
                at=("Catalogue.java", "System.out.println(tshirt.describe());"),
            ),
        ),
    ),
    expected_output=(
        "Red T-shirt [cotton, red], 180 g\nT-shirt [cotton], 180 g\nE-book [], 12 MB\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/prototype",
    example_url="https://refactoring.guru/design-patterns/prototype/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Prototype, from p. 117 - the original "
        "formulation, including the prototype manager (registry).",
        "Bloch, Effective Java, 3rd ed. (2018), Item 13 - override clone judiciously; "
        "why copy constructors and copy factories are the better route in Java.",
    ],
)
