"""The Mediator pattern, refactored into place one step at a time.

Facts are cross-checked against
https://refactoring.guru/design-patterns/mediator and grounded in the Gang of
Four's original formulation. The example domain (the widgets of a checkout page
and the rules between them) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

PICKER_PROBLEM = """\
public class DeliveryPicker {

    // Knows the other two widgets, and must tell them itself.
    CouponBox coupon;
    Summary summary;
    String choice = "standard";

    public void choose(String choice) {
        this.choice = choice;
        summary.update(choice, coupon.code);
    }
}
"""

COUPON_PROBLEM = """\
public class CouponBox {

    // Knows the other two widgets and a shop rule about one of
    // them. It cannot be reused on any page without both.
    DeliveryPicker picker;
    Summary summary;
    String code = "";

    public void enter(String code) {
        this.code = code;
        if (code.equals("FREESHIP")) {
            picker.choose("standard");
        }
        summary.update(picker.choice, code);
    }
}
"""

SUMMARY_PROBLEM = """\
public class Summary {

    String text = "";

    public void update(String delivery, String coupon) {
        boolean express = delivery.equals("express");
        boolean free = coupon.equals("FREESHIP") && !express;
        long cents = 2000 + (free ? 0 : express ? 900 : 400);
        text = delivery + " delivery, total " + cents;
    }
}
"""

MEDIATOR_INTERFACE = """\
public interface CheckoutMediator {

    void changed(Widget sender);
}
"""

WIDGET = """\
public abstract class Widget {

    private CheckoutMediator mediator;

    public void attach(CheckoutMediator mediator) {
        this.mediator = mediator;
    }

    // A widget reports that it changed, and nothing more. What
    // happens next is not its business.
    protected void changed() {
        if (mediator != null) {
            mediator.changed(this);
        }
    }
}
"""

PICKER = """\
public class DeliveryPicker extends Widget {

    private String choice = "standard";

    public void choose(String choice) {
        this.choice = choice;
        changed();
    }

    public String choice() {
        return choice;
    }
}
"""

COUPON = """\
public class CouponBox extends Widget {

    private String code = "";

    public void enter(String code) {
        this.code = code;
        changed();
    }

    public String code() {
        return code;
    }
}
"""

SUMMARY = """\
public class Summary {

    private String text = "";

    public void show(String text) {
        this.text = text;
    }

    public String text() {
        return text;
    }
}
"""

PAGE = """\
public final class CheckoutPage implements CheckoutMediator {

    private final DeliveryPicker picker = new DeliveryPicker();
    private final CouponBox coupon = new CouponBox();
    private final Summary summary = new Summary();

    public CheckoutPage() {
        picker.attach(this);
        coupon.attach(this);
    }

    // Every rule about how the widgets affect each other lives
    // here, and only here.
    @Override
    public void changed(Widget sender) {
        boolean freeShip = coupon.code().equals("FREESHIP");
        if (sender == coupon && freeShip
                && picker.choice().equals("express")) {
            // Free shipping is standard only. The picker's own
            // change notice will refresh the summary.
            picker.choose("standard");
            return;
        }
        summary.show(describe());
    }

    private String describe() {
        boolean express = picker.choice().equals("express");
        boolean freeShip = coupon.code().equals("FREESHIP");
        boolean free = freeShip && !express;
        long cents = 2000 + (free ? 0 : express ? 900 : 400);
        return picker.choice() + " delivery, total " + cents;
    }

    public DeliveryPicker picker() {
        return picker;
    }

    public CouponBox coupon() {
        return coupon;
    }

    public Summary summary() {
        return summary;
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        CheckoutPage page = new CheckoutPage();
        page.picker().choose("express");
        System.out.println(page.summary().text());

        page.coupon().enter("FREESHIP");
        System.out.println(page.summary().text());
    }
}
"""

MEDIATOR = build_pattern(
    id="mediator",
    name="Mediator",
    category=Category.BEHAVIORAL,
    intent=(
        "Stop components from talking to each other directly: they report to one "
        "mediator object, which holds the rules of how they interact."
    ),
    when_to_use=[
        "Components are tangled in a web of references, so changing one means "
        "changing the others.",
        "A component cannot be reused elsewhere because it depends on too many others.",
        "The rules of how components affect each other are scattered across them and "
        "should live in one place.",
        "You find yourself creating many component subclasses just to reuse some basic "
        "behaviour in different contexts.",
    ],
    pitfalls=[
        "The mediator can grow into a god object that knows and does too much.",
        "The interaction logic moves rather than disappears: one class now holds all of it.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="mediator", title="Mediator"),
        Lane(id="components", title="Components"),
    ],
    type_lanes={
        "Shop": "client",
        "CheckoutMediator": "mediator",
        "CheckoutPage": "mediator",
    },
    facts=[
        Fact(
            id="the-problem",
            text="Components that call each other directly form a web of "
            "dependencies: none can change or be reused alone.",
        ),
        Fact(
            id="report-to-mediator",
            text="Components know only the mediator interface, and simply report that "
            "something happened.",
        ),
        Fact(
            id="reusable-components",
            text="With no references to each other, components can be reused with a "
            "different mediator.",
        ),
        Fact(
            id="rules-in-one-place",
            text="The concrete mediator holds every rule about how the components "
            "affect each other.",
        ),
        Fact(
            id="many-to-one",
            text="Many-to-many links between components become one-to-many links with "
            "the mediator.",
        ),
        Fact(
            id="god-object",
            text="A mediator can grow into a god object; split it when it starts doing "
            "the components' own work.",
        ),
        Fact(
            id="vs-facade",
            text="A facade simplifies a subsystem that does not know it exists; a "
            "mediator's components know it and talk through it.",
        ),
        Fact(
            id="vs-observer",
            text="Observer sets up one-way subscriptions that can change at runtime. A "
            "popular way to build a mediator is on Observer, but components can just as "
            "well hold a permanent link to one mediator.",
        ),
    ],
    related=[
        Related(
            pattern_id="facade",
            distinction="Both stand between many objects, but a facade's subsystem "
            "ignores it; a mediator's components rely on it.",
        ),
        Related(
            pattern_id="observer",
            distinction="A popular mediator is built on Observer: it publishes, "
            "components subscribe. But Mediator is about where the rules live, and works "
            "without subscriptions too.",
        ),
        Related(
            pattern_id="command",
            distinction="Command makes one-way links between senders and receivers; "
            "Mediator removes direct links and routes everything through one object.",
        ),
        Related(
            pattern_id="chain-of-responsibility",
            distinction="A chain hands a request along until one handler deals with it; "
            "Mediator routes communication through one central object.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: widgets that know each other",
            role=StepRole.PITFALL,
            lane="components",
            explanation=(
                "The coupon box enforces a shop rule (free shipping is standard only) by "
                "reaching into the delivery picker, and both update the summary "
                "themselves. Each widget depends on the other two; none could be used "
                "on another page."
            ),
            files={
                "DeliveryPicker.java": PICKER_PROBLEM,
                "CouponBox.java": COUPON_PROBLEM,
                "Summary.java": SUMMARY_PROBLEM,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Report to a mediator, not to each other",
            role=StepRole.DECLARATION,
            lane="mediator",
            explanation=(
                "A CheckoutMediator hears that a widget changed. The Widget base class "
                "holds the one link every widget is allowed: to the mediator."
            ),
            files={"CheckoutMediator.java": MEDIATOR_INTERFACE, "Widget.java": WIDGET},
            teaches=("report-to-mediator",),
        ),
        StepSpec(
            title="Widgets that know no other widget",
            role=StepRole.IMPLEMENTATION,
            lane="components",
            explanation=(
                "The picker and the coupon box just record their value and report the "
                "change. The summary only shows text. The web of references is gone, "
                "and so are the shop rules."
            ),
            files={
                "DeliveryPicker.java": PICKER,
                "CouponBox.java": COUPON,
                "Summary.java": SUMMARY,
            },
            teaches=("reusable-components", "many-to-one"),
        ),
        StepSpec(
            title="One place for every rule",
            role=StepRole.CONNECTION,
            lane="mediator",
            explanation=(
                "CheckoutPage owns the widgets and decides what each change means: a "
                "FREESHIP coupon moves express delivery back to standard, and any change "
                "refreshes the summary."
            ),
            files={"CheckoutPage.java": PAGE},
            teaches=("rules-in-one-place",),
        ),
        StepSpec(
            title="Pick express, then enter a coupon",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Choosing express shows a total of 2900. Entering FREESHIP switches "
                "delivery back to standard, which is now free: 2000."
            ),
            files={"Shop.java": SHOP},
            teaches=("rules-in-one-place",),
        ),
        StepSpec(
            title="Run it: the coupon tells only the mediator",
            role=StepRole.CLIENT,
            lane="mediator",
            explanation=(
                "The coupon box records the code and reports the change. It has no idea "
                "that delivery is affected; the mediator decides that."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("report-to-mediator",),
        ),
        StepSpec(
            title="Run it: the mediator applies the rule",
            role=StepRole.CLIENT,
            lane="mediator",
            explanation=(
                "The picker changes, reports in turn, and this time the mediator just "
                "refreshes the summary. Every arrow between widgets goes through the "
                "mediator."
            ),
            reveal=Reveal.TRACE,
            trace_upto=5,
            teaches=("many-to-one",),
        ),
        StepSpec(
            title="Keep the mediator from growing too big",
            role=StepRole.PITFALL,
            lane="mediator",
            explanation=(
                "All the interaction logic now sits in one class, which can swell into a "
                "god object. A facade also stands in front of many objects, but they "
                "never know about it; and a popular way to build a mediator is on "
                "Observer."
            ),
            teaches=("god-object", "vs-facade", "vs-observer"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(id="coupon", label="coupon : CouponBox", type_name="CouponBox"),
            Actor(id="page", label="page : CheckoutPage", type_name="CheckoutPage"),
            Actor(id="picker", label="picker : DeliveryPicker", type_name="DeliveryPicker"),
            Actor(id="summary", label="summary : Summary", type_name="Summary"),
        ),
        messages=(
            MessageSpec(
                "main",
                "coupon",
                'enter("FREESHIP")',
                at=("Shop.java", 'enter("FREESHIP")'),
            ),
            MessageSpec(
                "coupon",
                "page",
                "changed(this)",
                at=("Widget.java", "mediator.changed(this);"),
            ),
            MessageSpec(
                "page",
                "picker",
                'choose("standard")',
                note="free shipping is standard only",
                at=("CheckoutPage.java", 'picker.choose("standard");'),
            ),
            MessageSpec(
                "picker",
                "page",
                "changed(this)",
                at=("Widget.java", "mediator.changed(this);"),
            ),
            MessageSpec(
                "page",
                "summary",
                "show(text)",
                note="standard delivery, total 2000",
                at=("CheckoutPage.java", "summary.show(describe());"),
            ),
        ),
    ),
    expected_output="express delivery, total 2900\nstandard delivery, total 2000\n",
    reference_url="https://refactoring.guru/design-patterns/mediator",
    example_url="https://refactoring.guru/design-patterns/mediator/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Mediator, from p. 273 - the original "
        "formulation, with colleagues that know only their mediator.",
    ],
)
