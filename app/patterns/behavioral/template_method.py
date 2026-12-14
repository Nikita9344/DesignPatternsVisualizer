"""The Template Method pattern, refactored into place one step at a time.

Facts are cross-checked against
https://refactoring.guru/design-patterns/template-method and grounded in the
Gang of Four's original formulation. The example domain (dispatching domestic
and international shipments) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Related, Reveal, StepRole

DOMESTIC_PROBLEM = """\
public class DomesticShipment {

    // The same sequence as InternationalShipment, copied. A
    // change to the order of steps must be made in both.
    public void dispatch(String orderId) {
        System.out.println("pick items for " + orderId);
        System.out.println("pack in a box");
        System.out.println("print a local label");
    }
}
"""

INTERNATIONAL_PROBLEM = """\
public class InternationalShipment {

    public void dispatch(String orderId) {
        System.out.println("pick items for " + orderId);
        System.out.println("pack in a crate");
        System.out.println("fill in a customs form");
        System.out.println("print an international label");
    }
}
"""

SHIPMENT_STEPS = """
    // A default step: the same for every shipment, though a
    // subclass may override it.
    protected void pick(String orderId) {
        System.out.println("pick items for " + orderId);
    }

    // Abstract steps: every subclass must supply them.
    protected abstract void pack();

    protected abstract void label();

    // A hook: off by default, for subclasses to opt in to.
    protected boolean needsCustoms() {
        return false;
    }

    protected void fillCustomsForm() {
        System.out.println("fill in a customs form");
    }
}
"""

TEMPLATE_BODY = """\
        pick(orderId);
        pack();
        if (needsCustoms()) {
            fillCustomsForm();
        }
        label();
    }
"""

SHIPMENT_FINAL = (
    """\
public abstract class Shipment {

    // The template method: the order of the steps is fixed here,
    // once. final, so no subclass can reorder or skip them.
    public final void dispatch(String orderId) {
"""
    + TEMPLATE_BODY
    + SHIPMENT_STEPS
)

SHIPMENT_OPEN = (
    """\
public abstract class Shipment {

    // Not final: a subclass may override dispatch() itself, and
    // silently skip or reorder the steps.
    public void dispatch(String orderId) {
"""
    + TEMPLATE_BODY
    + SHIPMENT_STEPS
)

DOMESTIC = """\
public class DomesticShipment extends Shipment {

    @Override
    protected void pack() {
        System.out.println("pack in a box");
    }

    @Override
    protected void label() {
        System.out.println("print a local label");
    }
}
"""

INTERNATIONAL = """\
public class InternationalShipment extends Shipment {

    @Override
    protected void pack() {
        System.out.println("pack in a crate");
    }

    @Override
    protected void label() {
        System.out.println("print an international label");
    }

    // Opts in to the hook, and so to the customs step.
    @Override
    protected boolean needsCustoms() {
        return true;
    }
}
"""

WAREHOUSE = """\
public class Warehouse {

    public static void main(String[] args) {
        new DomesticShipment().dispatch("A-17");
        new InternationalShipment().dispatch("B-42");
    }
}
"""

TEMPLATE_METHOD = build_pattern(
    id="template-method",
    name="Template Method",
    category=Category.BEHAVIORAL,
    intent=(
        "Fix the skeleton of an algorithm in a base class, and let subclasses fill in "
        "or adjust individual steps without changing the order."
    ),
    when_to_use=[
        "Several classes run the same sequence of steps and differ in only some of them.",
        "The order of the steps must be guaranteed, while some steps vary.",
        "Subclasses should be able to extend an algorithm only at chosen points.",
    ],
    pitfalls=[
        "Variation is fixed by inheritance, at compile time, and a class has only one "
        "base class.",
        "The more steps and hooks, the harder the base class is to understand and keep "
        "stable.",
        "A subclass that suppresses a default step can break what the skeleton expects, "
        "a Liskov Substitution violation.",
        "Clients are limited to the skeleton the base class provides.",
    ],
    layout={
        "Shipment": (1, 0),
        "DomesticShipment": (0, 1),
        "InternationalShipment": (1, 1),
        "Warehouse": (0, 2),
    },
    facts=[
        Fact(
            id="the-problem",
            text="Classes that copy the same sequence of steps drift apart, and a change "
            "to the sequence must be made in each.",
        ),
        Fact(
            id="skeleton",
            text="The template method in the base class fixes the order of the steps and "
            "calls each one.",
        ),
        Fact(
            id="final",
            text="In Java, make the template method final so subclasses cannot reorder "
            "or skip steps.",
        ),
        Fact(
            id="step-kinds",
            text="Steps are abstract (must be supplied), default (may be overridden) or "
            "hooks (empty or off unless a subclass opts in).",
        ),
        Fact(
            id="hollywood",
            text="The base class calls the subclass's code, not the other way round: "
            "'don't call us, we'll call you'.",
        ),
        Fact(
            id="inheritance-limits",
            text="Variation comes from inheritance: fixed at compile time, one base class "
            "only.",
        ),
        Fact(
            id="vs-strategy",
            text="Template Method varies steps through subclasses, decided at class "
            "level; Strategy supplies behaviour through an object, so it can change at "
            "runtime.",
        ),
    ],
    related=[
        Related(
            pattern_id="strategy",
            distinction="Template Method alters parts of an algorithm by inheritance, so "
            "it is static; Strategy supplies behaviour as an object and can change at "
            "runtime.",
        ),
        Related(
            pattern_id="factory-method",
            distinction="A factory method is a specialisation of Template Method, and "
            "may also be one step of a larger one.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: the same steps, copied",
            role=StepRole.PITFALL,
            explanation=(
                "Domestic and international shipments go through nearly the same steps. "
                "The sequence is copied into both classes, so a change to it, say "
                "weighing every parcel, has to be made twice."
            ),
            files={
                "DomesticShipment.java": DOMESTIC_PROBLEM,
                "InternationalShipment.java": INTERNATIONAL_PROBLEM,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Fix the order of the steps once",
            role=StepRole.DECLARATION,
            explanation=(
                "Shipment's dispatch() is the template method: it calls the steps in "
                "order. Picking is a default step, packing and labelling are abstract, "
                "and customs is a hook that is off unless switched on. The walkthrough "
                "continues with a final template method."
            ),
            options=(
                OptionSpec(
                    key="final",
                    title="Seal the template (final)",
                    explanation=(
                        "Subclasses can change steps but never the sequence. This is "
                        "the guarantee the pattern exists to give."
                    ),
                    files={"Shipment.java": SHIPMENT_FINAL},
                    recommended=True,
                ),
                OptionSpec(
                    key="open",
                    title="Leave it overridable",
                    explanation=(
                        "A subclass could override dispatch() itself and skip the "
                        "customs check. Nothing in the compiler would stop it."
                    ),
                    files={"Shipment.java": SHIPMENT_OPEN},
                ),
            ),
            teaches=("skeleton", "final", "step-kinds"),
        ),
        StepSpec(
            title="Subclasses fill in only what differs",
            role=StepRole.IMPLEMENTATION,
            explanation=(
                "Each shipment now supplies just its packing and its label. The "
                "international one also switches the customs hook on. Neither has a "
                "dispatch() of its own any more."
            ),
            files={
                "DomesticShipment.java": DOMESTIC,
                "InternationalShipment.java": INTERNATIONAL,
            },
            teaches=("step-kinds", "hollywood"),
        ),
        StepSpec(
            title="Dispatch one of each",
            role=StepRole.CLIENT,
            explanation=(
                "The warehouse calls the same dispatch() on both. Both follow one "
                "sequence; only the international one fills in a customs form."
            ),
            files={"Warehouse.java": WAREHOUSE},
            teaches=("skeleton",),
        ),
        StepSpec(
            title="Run it: the base class drives",
            role=StepRole.CLIENT,
            explanation=(
                "dispatch() runs in Shipment. It picks with the inherited default, then "
                "calls back into the subclass to pack."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("hollywood",),
        ),
        StepSpec(
            title="Run it: the hook switches a step on",
            role=StepRole.CLIENT,
            explanation=(
                "The international shipment answers yes to the hook, so the customs step "
                "runs before the label. For a domestic shipment it is skipped."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("step-kinds",),
        ),
        StepSpec(
            title="Know the price of inheritance",
            role=StepRole.PITFALL,
            explanation=(
                "Each shipment kind is a subclass, chosen at compile time, and a class "
                "can have only one base class. To swap behaviour at runtime instead, "
                "pass in an object: that is Strategy."
            ),
            teaches=("inheritance-limits", "vs-strategy"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Warehouse"),
            Actor(
                id="intl",
                label=": InternationalShipment",
                type_name="InternationalShipment",
            ),
        ),
        messages=(
            MessageSpec(
                "main",
                "intl",
                'dispatch("B-42")',
                note="runs Shipment's template",
                at=("Warehouse.java", 'dispatch("B-42");'),
            ),
            MessageSpec(
                "intl",
                "intl",
                "pick(orderId)",
                kind="self",
                note="default, inherited",
                at=("Shipment.java", "pick(orderId);"),
            ),
            MessageSpec(
                "intl",
                "intl",
                "pack()",
                kind="self",
                note="its own: a crate",
                at=("Shipment.java", "        pack();"),
            ),
            MessageSpec(
                "intl",
                "intl",
                "needsCustoms()",
                kind="self",
                note="hook switched on: true",
                at=("Shipment.java", "if (needsCustoms()) {"),
            ),
            MessageSpec(
                "intl",
                "intl",
                "fillCustomsForm()",
                kind="self",
                at=("Shipment.java", "fillCustomsForm();"),
            ),
            MessageSpec(
                "intl",
                "intl",
                "label()",
                kind="self",
                note="its own",
                at=("Shipment.java", "        label();"),
            ),
        ),
        fragments=(Fragment(kind="opt", label="needsCustoms()", first=4, last=4),),
    ),
    expected_output=(
        "pick items for A-17\n"
        "pack in a box\n"
        "print a local label\n"
        "pick items for B-42\n"
        "pack in a crate\n"
        "fill in a customs form\n"
        "print an international label\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/template-method",
    example_url="https://refactoring.guru/design-patterns/template-method/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Template Method, pp. 325-330 - the original "
        "formulation, including hook operations.",
    ],
)
