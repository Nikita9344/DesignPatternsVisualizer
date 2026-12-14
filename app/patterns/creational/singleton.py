"""The Singleton pattern, built up one step at a time in Java.

Content is cross-checked against https://refactoring.guru/design-patterns/singleton
and grounded in *Effective Java* (3rd ed.) items 3 and 83 for the static
holder idiom and the enum singleton.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Related, Reveal, StepRole

FILE = "AppConfig.java"

DECLARED = """\
public final class AppConfig {
}
"""

WITH_FIELD = """\
public final class AppConfig {

    private static AppConfig instance;
}
"""

WITH_PRIVATE_CONSTRUCTOR = """\
public final class AppConfig {

    private static AppConfig instance;

    private final String environment;

    private AppConfig(String environment) {
        this.environment = environment;
    }
}
"""

LAZY = """\
public final class AppConfig {

    private static AppConfig instance;

    private final String environment;

    private AppConfig(String environment) {
        this.environment = environment;
    }

    public static AppConfig getInstance(String environment) {
        if (instance == null) {
            instance = new AppConfig(environment);
        }
        return instance;
    }
}
"""

DOUBLE_CHECKED = """\
public final class AppConfig {

    // `volatile` is what makes double-checked locking
    // correct. Without it, one thread can see a non-null
    // reference to an object another thread is still building.
    private static volatile AppConfig instance;

    private final String environment;

    private AppConfig(String environment) {
        this.environment = environment;
    }

    public static AppConfig getInstance(String environment) {
        // Read the volatile field once into a local: on the
        // common path this costs one volatile read, not two.
        // (Effective Java, item 83.)
        AppConfig result = instance;
        if (result != null) {
            return result;
        }
        synchronized (AppConfig.class) {
            if (instance == null) {
                instance = new AppConfig(environment);
            }
            return instance;
        }
    }
}
"""

HOLDER = """\
public final class AppConfig {

    private final String environment;

    private AppConfig(String environment) {
        this.environment = environment;
    }

    private static final class Holder {
        private static final AppConfig INSTANCE =
            new AppConfig("production");
    }

    public static AppConfig getInstance() {
        return Holder.INSTANCE;
    }
}
"""

ENUM_FORM = """\
public enum AppConfig {

    INSTANCE;

    private final String environment = "production";

    public String setting(String key) {
        return environment + "." + key;
    }
}
"""

WITH_CLIENT = """\
public final class AppConfig {

    private final String environment;

    private AppConfig(String environment) {
        this.environment = environment;
    }

    private static final class Holder {
        private static final AppConfig INSTANCE =
            new AppConfig("production");
    }

    public static AppConfig getInstance() {
        return Holder.INSTANCE;
    }

    public String setting(String key) {
        return environment + "." + key;
    }

    public static void main(String[] args) {
        AppConfig first = AppConfig.getInstance();
        AppConfig second = AppConfig.getInstance();

        System.out.println(first.setting("timeout"));
        System.out.println("Same object? " + (first == second));
    }
}
"""

SINGLETON = build_pattern(
    id="singleton",
    name="Singleton",
    category=Category.CREATIONAL,
    intent=(
        "Guarantee that a class is instantiated exactly once, and give every caller "
        "one well-known way to reach that instance."
    ),
    when_to_use=[
        "The object owns a single shared resource and a second copy would be wrong, "
        "not merely wasteful: a connection pool, an in-process cache, a parsed "
        "configuration file.",
        "Callers scattered across the system need the same instance, and threading it "
        "through every constructor in between would be worse than reaching for it.",
        "You want the compiler to enforce the limit. A private constructor makes a "
        "second instance impossible; a comment asking people not to create one does "
        "not survive contact with a deadline.",
    ],
    pitfalls=[
        "It is global mutable state with better manners. Any code can reach it, so "
        "coupling collects in places no type signature will show you.",
        "The class ends up with two jobs: its actual purpose, and policing how many "
        "of itself exist. That is a Single Responsibility Principle violation, and a "
        "large part of why many engineers treat the pattern as an antipattern.",
        "Unit tests are the first casualty. A private constructor cannot be called "
        "and a static method cannot be overridden, so there is no seam to inject a "
        "fake through. An interface plus an injected instance usually tests better.",
        "Lazy initialisation and threads interact badly. Miss the volatile or get the "
        "locking subtly wrong and you have shipped a race that only shows up under "
        "load, on someone else's machine.",
        "Reflection, deserialization and cloning can each manufacture a second "
        "instance of a class-based singleton. The enum form is the only variant "
        "immune to all three.",
    ],
    facts=[
        Fact(
            id="class-owns-uniqueness",
            text="The class itself guarantees there is one instance; callers cannot "
            "get a second one by accident.",
        ),
        Fact(
            id="private-constructor",
            text="A private constructor is what enforces it: outside the class, `new` "
            "does not compile.",
        ),
        Fact(
            id="single-access-point",
            text="Every caller reaches the instance through one static method instead "
            "of constructing it.",
        ),
        Fact(
            id="lazy-init",
            text="Lazy initialisation delays construction until first use, which is "
            "exactly what makes it a threading problem.",
        ),
        Fact(
            id="race-without-sync",
            text="Unsynchronised lazy initialisation is a race: two threads can each "
            "build an instance.",
        ),
        Fact(
            id="volatile-for-dcl",
            text="Double-checked locking is only correct when the field is `volatile`.",
        ),
        Fact(
            id="holder-idiom",
            text="The holder idiom is lazy and thread-safe with no locks, because the "
            "JVM initialises a class exactly once.",
        ),
        Fact(
            id="enum-is-safest",
            text="An enum singleton cannot be duplicated by reflection or "
            "deserialization; a class-based one can.",
        ),
        Fact(
            id="same-object",
            text="Every call returns the very same object, which `==` confirms.",
        ),
        Fact(
            id="global-state-cost",
            text="It is global state: dependencies become hidden and tests struggle to "
            "substitute a fake.",
        ),
        Fact(
            id="srp-cost",
            text="The class takes on a second job, policing its own cardinality, which "
            "breaks Single Responsibility.",
        ),
    ],
    related=[
        Related(
            pattern_id="flyweight",
            distinction="Flyweight also shares instances, but keeps many immutable ones "
            "keyed by their state. Singleton keeps exactly one, and that one may be "
            "mutable.",
        ),
        Related(
            pattern_id="facade",
            distinction="A Facade is often made a Singleton: one entry point to a "
            "subsystem is usually enough.",
        ),
        Related(
            pattern_id="abstract-factory",
            distinction="Factories, builders and prototype registries are frequently "
            "singletons themselves.",
        ),
    ],
    steps=[
        StepSpec(
            title="Declare the class",
            role=StepRole.DECLARATION,
            explanation=(
                "Start from the class that should exist exactly once. Marking it final "
                "matters: a subclass would be a second kind of AppConfig, which quietly "
                "breaks the one-instance guarantee."
            ),
            files={FILE: DECLARED},
            teaches=("class-owns-uniqueness",),
        ),
        StepSpec(
            title="Hold the sole instance in a private static field",
            role=StepRole.CONNECTION,
            explanation=(
                "The single instance lives on the class itself, not on any caller. It "
                "is private so no one outside can swap it for a different object, and "
                "static so there is one slot rather than one per object. The diagram "
                "shows it as the class pointing at itself."
            ),
            files={FILE: WITH_FIELD},
            teaches=("class-owns-uniqueness",),
        ),
        StepSpec(
            title="Make the constructor private",
            role=StepRole.PROTECTION,
            explanation=(
                "This is the step that actually enforces the pattern. With a private "
                "constructor, `new AppConfig(...)` fails to compile anywhere outside the "
                "class, so the class's own static code is the only thing that can ever "
                "create an instance."
            ),
            files={FILE: WITH_PRIVATE_CONSTRUCTOR},
            teaches=("private-constructor",),
        ),
        StepSpec(
            title="Expose getInstance() with lazy initialisation",
            role=StepRole.ACCESS,
            explanation=(
                "Clients now need a way in. getInstance builds the object on the first "
                "call and returns that same object on every later call, so nothing is "
                "constructed until it is actually needed."
            ),
            files={FILE: LAZY},
            teaches=("single-access-point", "lazy-init"),
        ),
        StepSpec(
            title="Choose a thread-safe form",
            role=StepRole.PROTECTION,
            explanation=(
                "The lazy version is a race: two threads can both see a null instance "
                "and both construct one. There are three correct fixes. This "
                "walkthrough continues with the holder idiom; use the tabs to compare "
                "the other two."
            ),
            options=(
                OptionSpec(
                    key="double-checked",
                    title="Double-checked locking",
                    explanation=(
                        "Lock only while the instance is missing, and check again inside "
                        "the lock, because another thread may have won the race. The "
                        "volatile keyword is not optional: without it a thread can see a "
                        "half-built object."
                    ),
                    files={FILE: DOUBLE_CHECKED},
                ),
                OptionSpec(
                    key="holder",
                    title="Static holder idiom",
                    explanation=(
                        "The JVM initialises a class exactly once, under its own lock. "
                        "Putting the instance in a nested class gets you lazy and "
                        "thread-safe with no volatile and no synchronized: Holder loads "
                        "on the first call to getInstance. The trade-off is that the "
                        "instance can no longer take a runtime argument."
                    ),
                    files={FILE: HOLDER},
                    recommended=True,
                ),
                OptionSpec(
                    key="enum",
                    title="Enum singleton",
                    explanation=(
                        "The JVM guarantees one instance per enum constant, and both "
                        "serialization and reflection refuse to create more, so this is "
                        "the only form that cannot be duplicated. The cost: an enum "
                        "cannot extend a class."
                    ),
                    files={FILE: ENUM_FORM},
                ),
            ),
            teaches=(
                "race-without-sync",
                "volatile-for-dcl",
                "holder-idiom",
                "enum-is-safest",
            ),
        ),
        StepSpec(
            title="Call it from client code",
            role=StepRole.CLIENT,
            explanation=(
                "Clients never say new. They ask the class for its instance, twice here, "
                "so the next steps can watch what that does at runtime."
            ),
            files={FILE: WITH_CLIENT},
            teaches=("single-access-point",),
        ),
        StepSpec(
            title="Run it: the first call builds the instance",
            role=StepRole.CLIENT,
            explanation=(
                "The first getInstance() touches Holder, so the JVM initialises it and "
                "the one and only AppConfig is constructed. Nothing existed before this "
                "call."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("lazy-init", "holder-idiom"),
        ),
        StepSpec(
            title="Run it: the second call returns the same object",
            role=StepRole.CLIENT,
            explanation=(
                "Holder is already initialised, so the second call builds nothing and "
                "hands back the same reference. The program prints `Same object? true`."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("same-object",),
        ),
        StepSpec(
            title="Know what it costs",
            role=StepRole.PITFALL,
            explanation=(
                "A singleton is global state with a nicer interface. Code that reaches "
                "for it hides a dependency that no constructor reveals, and tests cannot "
                "easily replace it. Reach for it when one instance is a real constraint, "
                "not a convenience."
            ),
            teaches=("global-state-cost", "srp-cost"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="AppConfig"),
            Actor(id="cls", label="AppConfig (class)", type_name="AppConfig"),
            Actor(id="instance", label="instance : AppConfig", type_name="AppConfig"),
        ),
        messages=(
            MessageSpec(
                "main",
                "cls",
                "getInstance()",
                at=(FILE, "AppConfig first = AppConfig.getInstance();"),
            ),
            MessageSpec(
                "cls",
                "instance",
                'new AppConfig("production")',
                kind="create",
                note="Holder is initialised now, exactly once",
                at=(FILE, 'new AppConfig("production");'),
            ),
            MessageSpec("cls", "main", "instance", kind="return"),
            MessageSpec(
                "main",
                "cls",
                "getInstance()",
                at=(FILE, "AppConfig second = AppConfig.getInstance();"),
            ),
            MessageSpec(
                "cls",
                "main",
                "the same instance",
                kind="return",
                note="nothing is constructed",
            ),
            MessageSpec(
                "main",
                "instance",
                'setting("timeout")',
                at=(FILE, 'first.setting("timeout")'),
            ),
        ),
        fragments=(Fragment(kind="opt", label="first call only", first=1, last=1),),
    ),
    expected_output="production.timeout\nSame object? true\n",
    reference_url="https://refactoring.guru/design-patterns/singleton",
    example_url="https://refactoring.guru/design-patterns/singleton/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Singleton, from p. 127 - the original "
        "formulation of the pattern.",
        "Bloch, Effective Java, 3rd ed. (2018), Item 3 (enforce the singleton "
        "property) and Item 83 (lazy initialisation) - the source of the static "
        "holder idiom and the local-variable form of double-checked locking.",
        "Goetz et al., Java Concurrency in Practice (2006), section 16.2.4 - "
        "double-checked locking, and why the field must be volatile.",
    ],
)
