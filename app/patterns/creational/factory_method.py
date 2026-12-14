"""The Factory Method pattern, refactored into place one step at a time.

Content is cross-checked against
https://refactoring.guru/design-patterns/factory-method and grounded in the
Gang of Four's original formulation. The example domain (an online store
notifying customers that an order has shipped) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------

EMAIL_CONCRETE = """\
public class EmailNotification {

    public void send(String text) {
        System.out.println("Email: " + text);
    }
}
"""

SMS_CONCRETE = """\
public class SmsNotification {

    public void send(String text) {
        System.out.println("SMS: " + text);
    }
}
"""

NOTIFICATION = """\
public interface Notification {

    void send(String text);
}
"""

EMAIL = """\
public class EmailNotification implements Notification {

    @Override
    public void send(String text) {
        System.out.println("Email: " + text);
    }
}
"""

SMS = """\
public class SmsNotification implements Notification {

    @Override
    public void send(String text) {
        System.out.println("SMS: " + text);
    }
}
"""

PUSH = """\
public class PushNotification implements Notification {

    @Override
    public void send(String text) {
        System.out.println("Push: " + text);
    }
}
"""

# ---------------------------------------------------------------------------
# Creators
# ---------------------------------------------------------------------------

NOTIFIER_PROBLEM = """\
public class OrderNotifier {

    public void notifyCustomer(String orderId, String channel) {
        String text = "Order " + orderId + " has shipped";
        if (channel.equals("sms")) {
            new SmsNotification().send(text);
        } else {
            new EmailNotification().send(text);
        }
    }
}
"""

NOTIFIER_PARAMETERISED = """\
public class OrderNotifier {

    // A factory method: the only place that knows the
    // concrete classes. Business logic sees Notification.
    protected Notification createNotification(String channel) {
        if (channel.equals("sms")) {
            return new SmsNotification();
        }
        return new EmailNotification();
    }

    public void notifyCustomer(String orderId, String channel) {
        Notification notification = createNotification(channel);
        notification.send("Order " + orderId + " has shipped");
    }
}
"""

NOTIFIER_ABSTRACT = """\
public abstract class OrderNotifier {

    // The factory method. Each subclass decides which
    // Notification it returns.
    protected abstract Notification createNotification();

    public void notifyCustomer(String orderId) {
        Notification notification = createNotification();
        notification.send("Order " + orderId + " has shipped");
    }
}
"""

NOTIFIER_DEFAULT = """\
public class OrderNotifier {

    // A default product. Subclasses may override this,
    // but the base class works on its own.
    protected Notification createNotification() {
        return new EmailNotification();
    }

    public void notifyCustomer(String orderId) {
        Notification notification = createNotification();
        notification.send("Order " + orderId + " has shipped");
    }
}
"""

EMAIL_CREATOR = """\
public class EmailOrderNotifier extends OrderNotifier {

    @Override
    protected Notification createNotification() {
        return new EmailNotification();
    }
}
"""

SMS_CREATOR = """\
public class SmsOrderNotifier extends OrderNotifier {

    @Override
    protected Notification createNotification() {
        return new SmsNotification();
    }
}
"""

PUSH_CREATOR = """\
public class PushOrderNotifier extends OrderNotifier {

    @Override
    protected Notification createNotification() {
        return new PushNotification();
    }
}
"""

PUSH_CREATOR_SHARED = """\
public class PushOrderNotifier extends OrderNotifier {

    // One push client serves every order, so the factory
    // method hands back the same object each time.
    private static final Notification SHARED =
        new PushNotification();

    @Override
    protected Notification createNotification() {
        return SHARED;
    }
}
"""

# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

SHOP = """\
public class Shop {

    // The one place that picks a creator, decided once
    // from the customer's preference.
    static OrderNotifier notifierFor(String preference) {
        if (preference.equals("sms")) {
            return new SmsOrderNotifier();
        }
        return new EmailOrderNotifier();
    }

    public static void main(String[] args) {
        notifierFor("email").notifyCustomer("A-1001");
        notifierFor("sms").notifyCustomer("A-1002");
    }
}
"""

SHOP_WITH_PUSH = """\
public class Shop {

    // The one place that picks a creator, decided once
    // from the customer's preference.
    static OrderNotifier notifierFor(String preference) {
        if (preference.equals("sms")) {
            return new SmsOrderNotifier();
        }
        if (preference.equals("push")) {
            return new PushOrderNotifier();
        }
        return new EmailOrderNotifier();
    }

    public static void main(String[] args) {
        notifierFor("email").notifyCustomer("A-1001");
        notifierFor("sms").notifyCustomer("A-1002");
        notifierFor("push").notifyCustomer("A-1003");
    }
}
"""

NOTIFIER = "OrderNotifier.java"

FACTORY_METHOD = build_pattern(
    id="factory-method",
    name="Factory Method",
    category=Category.CREATIONAL,
    intent=(
        "Let a class rely on an interface for the objects it creates, and leave the "
        "choice of concrete class to its subclasses."
    ),
    when_to_use=[
        "Code must work with objects whose exact types it cannot know in advance, and "
        "new types will keep arriving.",
        "A library or framework should let its users plug in their own component by "
        "subclassing, without editing the framework's code.",
        "You want to hand back an existing object (a pooled connection, a shared "
        "client) instead of building a new one, which no constructor can do.",
    ],
    pitfalls=[
        "Every new product tends to bring a new creator subclass with it, so the class "
        "count grows in pairs.",
        "The decision about which creator to use does not disappear; it moves to the "
        "edge of the system. Keep it there, in one place.",
        "If there is only ever one product, the pattern is ceremony: a plain "
        "constructor call is clearer.",
        "A parameterised factory method brings the type switch back. Reach for it "
        "only when subclasses would genuinely multiply.",
    ],
    lanes=[
        Lane(id="product", title="Products"),
        Lane(id="creator", title="Creators"),
        Lane(id="client", title="Client"),
    ],
    type_lanes={
        "Notification": "product",
        "EmailNotification": "product",
        "SmsNotification": "product",
        "PushNotification": "product",
        "OrderNotifier": "creator",
        "EmailOrderNotifier": "creator",
        "SmsOrderNotifier": "creator",
        "PushOrderNotifier": "creator",
        "Shop": "client",
    },
    facts=[
        Fact(
            id="the-problem",
            text="Calling `new` on concrete classes inside business logic ties that "
            "logic to every one of them; each new type means editing it.",
        ),
        Fact(
            id="common-interface",
            text="Every product implements one interface, and the factory method "
            "returns that interface, never a concrete class.",
        ),
        Fact(
            id="creator-has-real-job",
            text="Creating products is not the creator's main job. Its business logic "
            "uses them, without knowing their concrete classes.",
        ),
        Fact(
            id="parameterised",
            text="A parameterised factory method picks the product from an argument. It "
            "isolates creation, but keeps a type switch.",
        ),
        Fact(
            id="subclasses-decide",
            text="The creator declares the factory method; each subclass decides which "
            "concrete product it returns.",
        ),
        Fact(
            id="abstract-or-default",
            text="The factory method can be abstract, forcing every subclass to choose, "
            "or return a default product.",
        ),
        Fact(
            id="choice-at-the-edge",
            text="Something still chooses the concrete creator, usually once, at the "
            "edge of the application.",
        ),
        Fact(
            id="runtime-dispatch",
            text="The creator's own code calls the factory method, and at runtime the "
            "subclass's override is what runs.",
        ),
        Fact(
            id="open-closed",
            text="Adding a product means adding classes, not editing the creator: it "
            "stays open for extension, closed for modification. Creation code also lives "
            "in one place, which keeps it easy to support.",
        ),
        Fact(
            id="not-always-new",
            text="A factory method may return an existing object (cached, pooled, "
            "shared), which a constructor never can.",
        ),
        Fact(
            id="subclass-cost",
            text="The cost is more classes: typically one creator subclass per product.",
        ),
        Fact(
            id="template-method-relative",
            text="Factory Method is a specialised Template Method: one overridable step "
            "inside the creator's algorithm.",
        ),
    ],
    related=[
        Related(
            pattern_id="abstract-factory",
            distinction="Abstract Factory groups several factory methods to create a "
            "whole family of related products. Factory Method creates one product.",
        ),
        Related(
            pattern_id="template-method",
            distinction="Factory Method is a Template Method whose overridable step "
            "happens to create an object.",
        ),
        Related(
            pattern_id="prototype",
            distinction="Prototype creates by cloning an existing object, so it needs no "
            "parallel hierarchy of creator subclasses.",
        ),
        Related(
            pattern_id="builder",
            distinction="Builder assembles one complex product step by step. Designs "
            "often start with Factory Method and grow into Builder.",
        ),
        Related(
            pattern_id="iterator",
            distinction="A collection can use a factory method to return the iterator "
            "that matches it, so callers never name the iterator's class.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: creation tangled into the logic",
            role=StepRole.PITFALL,
            lane="creator",
            explanation=(
                "OrderNotifier's job is telling customers their order shipped, but it "
                "also decides which concrete class to build, with `new` and an if. "
                "Adding push notifications means editing this method, and every other "
                "method written like it. The diagram shows the coupling: the notifier "
                "points straight at both concrete classes."
            ),
            files={
                "EmailNotification.java": EMAIL_CONCRETE,
                "SmsNotification.java": SMS_CONCRETE,
                NOTIFIER: NOTIFIER_PROBLEM,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Give every product one interface",
            role=StepRole.DECLARATION,
            lane="product",
            explanation=(
                "Before anything can depend on an abstraction, the abstraction has to "
                "exist. Notification declares what every channel can do, and the "
                "concrete classes implement it. OrderNotifier has not changed yet."
            ),
            files={
                "Notification.java": NOTIFICATION,
                "EmailNotification.java": EMAIL,
                "SmsNotification.java": SMS,
            },
            teaches=("common-interface",),
        ),
        StepSpec(
            title="Move creation into a factory method",
            role=StepRole.CREATION,
            lane="creator",
            explanation=(
                "Pull every `new` into one method that returns Notification. "
                "notifyCustomer now only talks to the interface, which is the point: "
                "its real job is notifying, not building. Choosing by argument like this "
                "is a parameterised factory method; the switch is isolated, but still "
                "there."
            ),
            files={NOTIFIER: NOTIFIER_PARAMETERISED},
            teaches=("creator-has-real-job", "parameterised"),
        ),
        StepSpec(
            title="Let subclasses decide",
            role=StepRole.IMPLEMENTATION,
            lane="creator",
            explanation=(
                "Replace the switch with polymorphism: the creator declares the factory "
                "method and each subclass returns its own product. The walkthrough "
                "continues with an abstract factory method; the tabs show the "
                "alternative, a default product subclasses may override."
            ),
            options=(
                OptionSpec(
                    key="abstract",
                    title="Abstract factory method",
                    explanation=(
                        "OrderNotifier becomes abstract and cannot be used directly: "
                        "every subclass must decide which Notification to create. The "
                        "channel parameter is gone, and so is the switch."
                    ),
                    files={
                        NOTIFIER: NOTIFIER_ABSTRACT,
                        "EmailOrderNotifier.java": EMAIL_CREATOR,
                        "SmsOrderNotifier.java": SMS_CREATOR,
                    },
                    recommended=True,
                ),
                OptionSpec(
                    key="default-product",
                    title="Default product",
                    explanation=(
                        "The base class stays concrete and creates email by default, so "
                        "only channels that differ need a subclass. Fewer classes, but "
                        "nothing forces a new creator to think about its product."
                    ),
                    files={
                        NOTIFIER: NOTIFIER_DEFAULT,
                        "SmsOrderNotifier.java": SMS_CREATOR,
                    },
                ),
            ),
            teaches=("subclasses-decide", "abstract-or-default"),
        ),
        StepSpec(
            title="Choose the creator at the edge",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Somebody still has to pick a concrete creator. Do it once, where the "
                "application is configured, and pass the OrderNotifier around from "
                "there. Shop depends on the abstract creator, not on any Notification."
            ),
            files={"Shop.java": SHOP},
            teaches=("choice-at-the-edge",),
        ),
        StepSpec(
            title="Run it: an email customer",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "notifyCustomer is OrderNotifier's code, written once. When it calls "
                "createNotification(), the JVM runs EmailOrderNotifier's override, so "
                "an EmailNotification is built and sent."
            ),
            reveal=Reveal.TRACE,
            trace_upto=5,
            teaches=("runtime-dispatch",),
        ),
        StepSpec(
            title="Run it: an SMS customer, same code",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "Exactly the same notifyCustomer runs again. Only the object it was "
                "called on differs, so a different override runs and an SmsNotification "
                "is sent. The business logic never learned which channel it used."
            ),
            reveal=Reveal.TRACE,
            trace_upto=10,
            teaches=("runtime-dispatch", "open-closed"),
        ),
        StepSpec(
            title="Add a channel without touching the creator",
            role=StepRole.IMPLEMENTATION,
            lane="product",
            explanation=(
                "Push notifications arrive: one new product, one new creator subclass, "
                "and one more branch at the edge in Shop. OrderNotifier.java has no "
                "changed lines; check its tab. That is Open/Closed in practice, and "
                "the price is the extra pair of classes."
            ),
            files={
                "PushNotification.java": PUSH,
                "PushOrderNotifier.java": PUSH_CREATOR,
                "Shop.java": SHOP_WITH_PUSH,
            },
            teaches=("open-closed", "subclass-cost"),
        ),
        StepSpec(
            title="Return an existing object when it helps",
            role=StepRole.CREATION,
            lane="creator",
            explanation=(
                "A factory method is just a method, so it does not have to build "
                "something new. PushOrderNotifier hands back one shared client every "
                "time. A constructor can never do that; it always produces a new "
                "object."
            ),
            files={"PushOrderNotifier.java": PUSH_CREATOR_SHARED},
            teaches=("not-always-new",),
        ),
        StepSpec(
            title="Know what it costs",
            role=StepRole.PITFALL,
            lane="creator",
            explanation=(
                "Look at the diagram: two parallel hierarchies that grow in pairs. That "
                "is the trade. Notice too that notifyCustomer is a small algorithm with "
                "one overridable step, which is why Factory Method is called a "
                "specialised Template Method."
            ),
            teaches=("subclass-cost", "template-method-relative"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Shop"),
            Actor(
                id="email-notifier",
                label="notifier : EmailOrderNotifier",
                type_name="EmailOrderNotifier",
            ),
            Actor(
                id="email", label="email : EmailNotification", type_name="EmailNotification"
            ),
            Actor(
                id="sms-notifier",
                label="notifier : SmsOrderNotifier",
                type_name="SmsOrderNotifier",
            ),
            Actor(id="sms", label="sms : SmsNotification", type_name="SmsNotification"),
        ),
        messages=(
            MessageSpec(
                "main",
                "email-notifier",
                "new EmailOrderNotifier()",
                kind="create",
                at=("Shop.java", "return new EmailOrderNotifier();"),
            ),
            MessageSpec(
                "main",
                "email-notifier",
                'notifyCustomer("A-1001")',
                at=("Shop.java", 'notifierFor("email").notifyCustomer("A-1001");'),
            ),
            MessageSpec(
                "email-notifier",
                "email-notifier",
                "createNotification()",
                kind="self",
                note="OrderNotifier calls it; the override runs",
                at=(NOTIFIER, "Notification notification = createNotification();"),
            ),
            MessageSpec(
                "email-notifier",
                "email",
                "new EmailNotification()",
                kind="create",
                at=("EmailOrderNotifier.java", "return new EmailNotification();"),
            ),
            MessageSpec(
                "email-notifier",
                "email",
                "send(text)",
                at=(NOTIFIER, "notification.send("),
            ),
            MessageSpec(
                "main",
                "sms-notifier",
                "new SmsOrderNotifier()",
                kind="create",
                at=("Shop.java", "return new SmsOrderNotifier();"),
            ),
            MessageSpec(
                "main",
                "sms-notifier",
                'notifyCustomer("A-1002")',
                at=("Shop.java", 'notifierFor("sms").notifyCustomer("A-1002");'),
            ),
            MessageSpec(
                "sms-notifier",
                "sms-notifier",
                "createNotification()",
                kind="self",
                note="the same OrderNotifier code, another override",
                at=(NOTIFIER, "Notification notification = createNotification();"),
            ),
            MessageSpec(
                "sms-notifier",
                "sms",
                "new SmsNotification()",
                kind="create",
                at=("SmsOrderNotifier.java", "return new SmsNotification();"),
            ),
            MessageSpec(
                "sms-notifier",
                "sms",
                "send(text)",
                at=(NOTIFIER, "notification.send("),
            ),
        ),
    ),
    expected_output=(
        "Email: Order A-1001 has shipped\n"
        "SMS: Order A-1002 has shipped\n"
        "Push: Order A-1003 has shipped\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/factory-method",
    example_url="https://refactoring.guru/design-patterns/factory-method/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Factory Method, from p. 107 - the original "
        "formulation, including parameterised factory methods.",
        "Bloch, Effective Java, 3rd ed. (2018), Item 1 - static factory methods. A "
        "different idea with a similar name, but the source of the point that a "
        "factory, unlike a constructor, may return an existing object.",
    ],
)
