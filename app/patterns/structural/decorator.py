"""The Decorator pattern, refactored into place one step at a time.

Content is cross-checked against https://refactoring.guru/design-patterns/decorator
and grounded in the Gang of Four's original formulation. The example domain
(a price wrapped in coupons, tax and gift wrapping) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Related, Reveal, StepRole

# ---------------------------------------------------------------------------
# The problem: a subclass per combination
# ---------------------------------------------------------------------------

ITEM_PRICE_PLAIN = """\
public class ItemPrice {

    private final String item;
    private final long cents;

    public ItemPrice(String item, long cents) {
        this.item = item;
        this.cents = cents;
    }

    public long cents() {
        return cents;
    }

    public String describe() {
        return item;
    }
}
"""

DISCOUNTED = """\
public class DiscountedItemPrice extends ItemPrice {

    public DiscountedItemPrice(String item, long cents) {
        super(item, cents);
    }

    @Override
    public long cents() {
        return Math.max(0, super.cents() - 500);
    }
}
"""

TAXED = """\
public class TaxedItemPrice extends ItemPrice {

    public TaxedItemPrice(String item, long cents) {
        super(item, cents);
    }

    @Override
    public long cents() {
        return super.cents() * 120 / 100;
    }
}
"""

DISCOUNTED_TAXED = """\
public class DiscountedTaxedItemPrice extends ItemPrice {

    public DiscountedTaxedItemPrice(String item, long cents) {
        super(item, cents);
    }

    // Both rules copied in again, in one fixed order.
    @Override
    public long cents() {
        return Math.max(0, super.cents() - 500) * 120 / 100;
    }
}
"""

# ---------------------------------------------------------------------------
# The pattern
# ---------------------------------------------------------------------------

PRICE = """\
public interface Price {

    long cents();

    String describe();
}
"""

ITEM_PRICE = """\
public class ItemPrice implements Price {

    private final String item;
    private final long cents;

    public ItemPrice(String item, long cents) {
        this.item = item;
        this.cents = cents;
    }

    @Override
    public long cents() {
        return cents;
    }

    @Override
    public String describe() {
        return item;
    }
}
"""

PRICE_DECORATOR = """\
public abstract class PriceDecorator implements Price {

    // Typed as the interface, so a decorator can wrap a plain
    // price or another decorator.
    protected final Price wrapped;

    protected PriceDecorator(Price wrapped) {
        this.wrapped = wrapped;
    }

    @Override
    public long cents() {
        return wrapped.cents();
    }

    @Override
    public String describe() {
        return wrapped.describe();
    }
}
"""

COUPON = """\
public class Coupon extends PriceDecorator {

    private final long offCents;

    public Coupon(Price wrapped, long offCents) {
        super(wrapped);
        this.offCents = offCents;
    }

    // Delegate first, then work on the result.
    @Override
    public long cents() {
        return Math.max(0, super.cents() - offCents);
    }

    @Override
    public String describe() {
        return super.describe() + " - coupon";
    }
}
"""

SALES_TAX = """\
public class SalesTax extends PriceDecorator {

    private final int percent;

    public SalesTax(Price wrapped, int percent) {
        super(wrapped);
        this.percent = percent;
    }

    @Override
    public long cents() {
        return super.cents() * (100 + percent) / 100;
    }

    @Override
    public String describe() {
        return super.describe() + " + " + percent + "% tax";
    }
}
"""

GIFT_WRAP = """\
public class GiftWrap extends PriceDecorator {

    public GiftWrap(Price wrapped) {
        super(wrapped);
    }

    @Override
    public long cents() {
        return super.cents() + 300;
    }

    @Override
    public String describe() {
        return super.describe() + " + gift wrap";
    }
}
"""

CHECKOUT_TWO_ORDERS = """\
public class Checkout {

    static void show(Price price) {
        String line = price.describe() + " = " + price.cents();
        System.out.println(line);
    }

    public static void main(String[] args) {
        Price teapot = new ItemPrice("Teapot", 2000);

        // The same two decorators, stacked in either order.
        Price coupon = new Coupon(teapot, 500);
        Price couponThenTax = new SalesTax(coupon, 20);
        Price taxed = new SalesTax(teapot, 20);
        Price taxThenCoupon = new Coupon(taxed, 500);

        show(couponThenTax);
        show(taxThenCoupon);
    }
}
"""

CHECKOUT = """\
public class Checkout {

    static void show(Price price) {
        String line = price.describe() + " = " + price.cents();
        System.out.println(line);
    }

    public static void main(String[] args) {
        Price teapot = new ItemPrice("Teapot", 2000);

        // The same two decorators, stacked in either order.
        Price coupon = new Coupon(teapot, 500);
        Price couponThenTax = new SalesTax(coupon, 20);
        Price taxed = new SalesTax(teapot, 20);
        Price taxThenCoupon = new Coupon(taxed, 500);

        // A third layer, added without any new combinations.
        Price gift = new GiftWrap(couponThenTax);

        show(couponThenTax);
        show(taxThenCoupon);
        show(gift);
    }
}
"""

DELEGATE_LINE = ("PriceDecorator.java", "return wrapped.cents();")

DECORATOR = build_pattern(
    id="decorator",
    name="Decorator",
    category=Category.STRUCTURAL,
    intent=(
        "Add behaviour to an object by wrapping it in another that has the same "
        "interface, so features can be combined at runtime."
    ),
    when_to_use=[
        "Behaviour needs to be added in combinations, and a subclass per combination "
        "would explode.",
        "Features should be switched on and off at runtime, per object, rather than "
        "fixed in a class hierarchy.",
        "Subclassing is awkward or impossible, for example because the class is final.",
    ],
    pitfalls=[
        "The order of the stack can change the result. Make the intended order explicit "
        "where the stack is built.",
        "Removing one decorator from the middle of a stack is awkward; you rebuild the "
        "stack instead.",
        "Code that builds deep stacks gets hard to read. Hide it behind a factory or "
        "builder when it grows.",
        "Many small wrapper objects can make debugging and stack traces harder to follow.",
    ],
    facts=[
        Fact(
            id="the-problem",
            text="Adding behaviour by subclassing needs a class per combination, fixed "
            "at compile time.",
        ),
        Fact(
            id="same-interface",
            text="A decorator implements the same interface as the object it wraps, so "
            "clients cannot tell wrapped from unwrapped.",
        ),
        Fact(
            id="wraps-the-interface",
            text="The wrapped field is typed as the interface, so decorators can wrap "
            "other decorators.",
        ),
        Fact(
            id="before-or-after",
            text="Each decorator does its own work before or after delegating to the "
            "object it wraps.",
        ),
        Fact(
            id="runtime-composition",
            text="Clients compose decorators at runtime, in any combination, without "
            "new subclasses.",
        ),
        Fact(
            id="order-matters",
            text="The order of the stack can change the result.",
        ),
        Fact(
            id="new-decorator-no-combinations",
            text="A new decorator is one class that combines with every other; "
            "subclassing would need one per combination.",
        ),
        Fact(
            id="hard-to-remove",
            text="Taking one decorator out of the middle of a stack is awkward.",
        ),
        Fact(
            id="vs-proxy-adapter",
            text="Adapter changes the interface. Proxy keeps it and usually manages its "
            "service itself. Decorator keeps it, and the client builds the stack.",
        ),
        Fact(
            id="skin-not-guts",
            text="Decorator changes an object's skin; Strategy changes its guts.",
        ),
    ],
    related=[
        Related(
            pattern_id="proxy",
            distinction="Same structure, different intent: a proxy controls access to "
            "its service and usually creates it; decorators are stacked by the client.",
        ),
        Related(
            pattern_id="adapter",
            distinction="Adapter gives an object a different interface. A decorator "
            "keeps the interface and adds behaviour.",
        ),
        Related(
            pattern_id="composite",
            distinction="A decorator is a composite with exactly one child, adding "
            "behaviour instead of combining results.",
        ),
        Related(
            pattern_id="strategy",
            distinction="Decorator changes behaviour from the outside, by wrapping. "
            "Strategy changes it from the inside, by swapping a part.",
        ),
        Related(
            pattern_id="chain-of-responsibility",
            distinction="Chain handlers may stop a request; decorators must always pass "
            "it on.",
        ),
        Related(
            pattern_id="prototype",
            distinction="Designs that stack many decorators or build big composites can "
            "clone structures with Prototype instead of rebuilding them.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: a subclass per combination",
            role=StepRole.PITFALL,
            explanation=(
                "A price can have a coupon, tax, or both, so there are three subclasses, "
                "and the last one copies the other two's rules in a fixed order. Add "
                "gift wrapping and the count roughly doubles."
            ),
            files={
                "ItemPrice.java": ITEM_PRICE_PLAIN,
                "DiscountedItemPrice.java": DISCOUNTED,
                "TaxedItemPrice.java": TAXED,
                "DiscountedTaxedItemPrice.java": DISCOUNTED_TAXED,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Declare the shared interface",
            role=StepRole.DECLARATION,
            explanation=(
                "Price is what both a plain price and every decorator will offer. The "
                "plain ItemPrice implements it."
            ),
            files={"Price.java": PRICE, "ItemPrice.java": ITEM_PRICE},
            teaches=("same-interface",),
        ),
        StepSpec(
            title="A base decorator wraps a Price",
            role=StepRole.CONNECTION,
            explanation=(
                "PriceDecorator is itself a Price that holds another Price and forwards "
                "every call to it. Because the field is typed as the interface, it can "
                "hold a plain price or another decorator."
            ),
            files={"PriceDecorator.java": PRICE_DECORATOR},
            teaches=("same-interface", "wraps-the-interface"),
        ),
        StepSpec(
            title="Concrete decorators add one behaviour each",
            role=StepRole.IMPLEMENTATION,
            explanation=(
                "Coupon and SalesTax each delegate first, then adjust the answer. Each "
                "rule now lives in exactly one class, and the three combination "
                "subclasses are deleted."
            ),
            files={"Coupon.java": COUPON, "SalesTax.java": SALES_TAX},
            remove=(
                "DiscountedItemPrice.java",
                "TaxedItemPrice.java",
                "DiscountedTaxedItemPrice.java",
            ),
            teaches=("before-or-after",),
        ),
        StepSpec(
            title="Stack them at runtime, and mind the order",
            role=StepRole.CLIENT,
            explanation=(
                "The client builds the combinations it needs from the pieces. The same "
                "two decorators in the two possible orders give different totals: a "
                "fixed coupon taken off before 20% tax saves more than one taken off "
                "after. The program prints 1800 and 1900."
            ),
            files={"Checkout.java": CHECKOUT_TWO_ORDERS},
            teaches=("runtime-composition", "order-matters"),
        ),
        StepSpec(
            title="Add a feature without a single combination",
            role=StepRole.IMPLEMENTATION,
            explanation=(
                "Gift wrapping is one new class, and it wraps anything: here, the "
                "coupon-then-tax price. With subclassing, it would have needed a version "
                "for every existing combination."
            ),
            files={"GiftWrap.java": GIFT_WRAP, "Checkout.java": CHECKOUT},
            teaches=("new-decorator-no-combinations",),
        ),
        StepSpec(
            title="Run it: the call travels inwards",
            role=StepRole.CLIENT,
            explanation=(
                "Asking the outer SalesTax for its price passes the call to the Coupon "
                "inside it, which passes it to the plain ItemPrice at the centre. Each "
                "layer only knows the next one in."
            ),
            reveal=Reveal.TRACE,
            trace_upto=3,
            teaches=("wraps-the-interface",),
        ),
        StepSpec(
            title="Run it: each layer works on the way out",
            role=StepRole.CLIENT,
            explanation=(
                "The answer comes back out through the layers: 2000 at the centre, 1500 "
                "after the coupon, 1800 after tax. Each decorator did its work after "
                "delegating."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("before-or-after", "order-matters"),
        ),
        StepSpec(
            title="Know its costs and its look-alikes",
            role=StepRole.PITFALL,
            explanation=(
                "Order matters, and pulling one layer out of the middle means rebuilding "
                "the stack. Proxy shares this exact structure but controls access to a "
                "service it usually creates itself. Adapter changes the interface "
                "instead of keeping it."
            ),
            teaches=("hard-to-remove", "vs-proxy-adapter", "skin-not-guts"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Checkout"),
            Actor(id="tax", label="couponThenTax : SalesTax", type_name="SalesTax"),
            Actor(id="coupon", label="coupon : Coupon", type_name="Coupon"),
            Actor(id="item", label="teapot : ItemPrice", type_name="ItemPrice"),
        ),
        messages=(
            MessageSpec(
                "main",
                "tax",
                "cents()",
                at=(
                    "Checkout.java",
                    'String line = price.describe() + " = " + price.cents();',
                ),
            ),
            MessageSpec(
                "tax",
                "coupon",
                "cents()",
                note="forwarded by PriceDecorator",
                at=DELEGATE_LINE,
            ),
            MessageSpec("coupon", "item", "cents()", at=DELEGATE_LINE),
            MessageSpec("item", "coupon", "2000", kind="return"),
            MessageSpec("coupon", "tax", "1500", kind="return", note="coupon taken off"),
            MessageSpec("tax", "main", "1800", kind="return", note="20% tax added"),
        ),
    ),
    expected_output=(
        "Teapot - coupon + 20% tax = 1800\n"
        "Teapot + 20% tax - coupon = 1900\n"
        "Teapot - coupon + 20% tax + gift wrap = 2100\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/decorator",
    example_url="https://refactoring.guru/design-patterns/decorator/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Decorator, from p. 175 - the original "
        "formulation, with the 'skin versus guts' comparison to Strategy.",
    ],
)
