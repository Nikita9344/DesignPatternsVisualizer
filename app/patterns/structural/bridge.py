"""The Bridge pattern, refactored into place one step at a time.

Content is cross-checked against https://refactoring.guru/design-patterns/bridge
and grounded in the Gang of Four's original formulation. The example domain
(sales reports rendered in several output formats) is this project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Lane, Related, Reveal, StepRole

# ---------------------------------------------------------------------------
# The problem: one class per combination
# ---------------------------------------------------------------------------

SUMMARY_HTML = """\
public class SummaryHtmlReport {

    public String render(int orders, long totalCents) {
        return "<h1>Sales</h1>"
            + "<p>total: " + totalCents + "c</p>";
    }
}
"""

SUMMARY_TEXT = """\
public class SummaryTextReport {

    public String render(int orders, long totalCents) {
        return "== Sales ==" + " total=" + totalCents + "c";
    }
}
"""

DETAILED_HTML = """\
public class DetailedHtmlReport {

    public String render(int orders, long totalCents) {
        return "<h1>Sales in detail</h1>"
            + "<p>orders: " + orders + "</p>"
            + "<p>total: " + totalCents + "c</p>"
            + "<p>average: " + totalCents / orders + "c</p>";
    }
}
"""

DETAILED_TEXT = """\
public class DetailedTextReport {

    public String render(int orders, long totalCents) {
        return "== Sales in detail =="
            + " orders=" + orders
            + " total=" + totalCents + "c"
            + " average=" + totalCents / orders + "c";
    }
}
"""

# ---------------------------------------------------------------------------
# The implementation hierarchy: output formats
# ---------------------------------------------------------------------------

RENDERER = """\
public interface Renderer {

    String heading(String text);

    String line(String label, String value);
}
"""

HTML_RENDERER = """\
public class HtmlRenderer implements Renderer {

    @Override
    public String heading(String text) {
        return "<h1>" + text + "</h1>";
    }

    @Override
    public String line(String label, String value) {
        return "<p>" + label + ": " + value + "</p>";
    }
}
"""

TEXT_RENDERER = """\
public class TextRenderer implements Renderer {

    @Override
    public String heading(String text) {
        return "== " + text + " ==";
    }

    @Override
    public String line(String label, String value) {
        return " " + label + "=" + value;
    }
}
"""

# ---------------------------------------------------------------------------
# The abstraction hierarchy: reports
# ---------------------------------------------------------------------------

REPORT = """\
public abstract class Report {

    // The bridge: the abstraction holds an implementation
    // and hands it every low-level formatting detail.
    protected final Renderer renderer;

    protected Report(Renderer renderer) {
        this.renderer = renderer;
    }

    public abstract String render(int orders, long totalCents);
}
"""

SUMMARY_REPORT = """\
public class SummaryReport extends Report {

    public SummaryReport(Renderer renderer) {
        super(renderer);
    }

    @Override
    public String render(int orders, long totalCents) {
        return renderer.heading("Sales")
            + renderer.line("total", totalCents + "c");
    }
}
"""

DETAILED_REPORT = """\
public class DetailedReport extends Report {

    public DetailedReport(Renderer renderer) {
        super(renderer);
    }

    @Override
    public String render(int orders, long totalCents) {
        return renderer.heading("Sales in detail")
            + renderer.line("orders", String.valueOf(orders))
            + renderer.line("total", totalCents + "c")
            + renderer.line("average", totalCents / orders + "c");
    }
}
"""

DASHBOARD = """\
public class Dashboard {

    public static void main(String[] args) {
        // Any report with any format, chosen at runtime.
        Report web = new SummaryReport(new HtmlRenderer());
        Report email = new DetailedReport(new TextRenderer());
        System.out.println(web.render(4, 10000));
        System.out.println(email.render(4, 10000));
    }
}
"""

COMBINATIONS = (
    "SummaryHtmlReport.java",
    "SummaryTextReport.java",
    "DetailedHtmlReport.java",
    "DetailedTextReport.java",
)

BRIDGE = build_pattern(
    id="bridge",
    name="Bridge",
    category=Category.STRUCTURAL,
    intent=(
        "Split a class that varies in two independent ways into two hierarchies, "
        "joined by composition, so each can grow on its own."
    ),
    when_to_use=[
        "A class varies along two independent dimensions (what it does and how it does "
        "it at a low level), and subclasses are multiplying.",
        "You want to choose, or even swap, the low-level implementation at runtime.",
        "You are designing up front and can see both dimensions growing.",
    ],
    pitfalls=[
        "Applied to a highly cohesive class, the split only adds indirection.",
        "It looks exactly like Strategy and State; choosing it by shape alone, without "
        "the two-dimensions problem, misleads readers.",
        "The implementation interface needs careful design: too narrow and the "
        "abstraction cannot express itself, too wide and every implementation suffers.",
    ],
    lanes=[
        Lane(id="reports", title="Reports (abstraction)"),
        Lane(id="renderers", title="Renderers (implementation)"),
        Lane(id="client", title="Client"),
    ],
    type_lanes={
        "SummaryHtmlReport": "reports",
        "SummaryTextReport": "reports",
        "DetailedHtmlReport": "reports",
        "DetailedTextReport": "reports",
        "Report": "reports",
        "SummaryReport": "reports",
        "DetailedReport": "reports",
        "Renderer": "renderers",
        "HtmlRenderer": "renderers",
        "TextRenderer": "renderers",
        "Dashboard": "client",
    },
    # The refined reports replace the four combination classes, so they take
    # over the cells those vacate and line up across from their renderers.
    layout={"SummaryReport": (0, 1), "DetailedReport": (0, 2)},
    facts=[
        Fact(
            id="the-problem",
            text="Two independent dimensions in one hierarchy multiply: each new "
            "variant of one needs a subclass for every variant of the other.",
        ),
        Fact(
            id="two-hierarchies",
            text="Bridge splits them into an abstraction hierarchy and an "
            "implementation hierarchy that vary independently.",
        ),
        Fact(
            id="composition",
            text="The abstraction holds a reference to an implementation and delegates "
            "the low-level work to it.",
        ),
        Fact(
            id="primitive-operations",
            text="The implementation interface need not mirror the abstraction's; it "
            "offers primitive operations the abstraction combines.",
        ),
        Fact(
            id="refined-abstractions",
            text="Refined abstractions add variants of the high-level logic without "
            "touching any implementation.",
        ),
        Fact(
            id="linear-growth",
            text="A new variant on either side costs one class, not one per combination.",
        ),
        Fact(
            id="runtime-choice",
            text="Because the link is composition, the implementation is chosen at "
            "runtime and can even be swapped.",
        ),
        Fact(
            id="designed-up-front",
            text="Bridge is usually designed up front; Adapter retrofits classes that "
            "already exist.",
        ),
        Fact(
            id="same-shape",
            text="Bridge, Strategy and State share one shape. What tells them apart is "
            "the problem being solved.",
        ),
    ],
    related=[
        Related(
            pattern_id="adapter",
            distinction="Adapter makes existing, incompatible classes work together. "
            "Bridge is planned so two hierarchies can evolve separately.",
        ),
        Related(
            pattern_id="strategy",
            distinction="Strategy has the same shape but swaps one algorithm. Bridge "
            "separates two whole dimensions of a design.",
        ),
        Related(
            pattern_id="abstract-factory",
            distinction="An abstract factory can hide which implementation each "
            "abstraction is paired with.",
        ),
        Related(
            pattern_id="builder",
            distinction="A builder's director plays the abstraction and the builders "
            "the implementations, a Bridge in all but name.",
        ),
        Related(
            pattern_id="state",
            distinction="State has the same shape, delegating to helper objects. "
            "State's helpers switch as the object changes; Bridge's implementation is "
            "paired with the abstraction by design.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: one class per combination",
            role=StepRole.PITFALL,
            lane="reports",
            explanation=(
                "Two kinds of report times two output formats makes four classes, and "
                "the HTML markup is duplicated between two of them. A PDF format would "
                "add two more classes; a third report, three more. The two dimensions "
                "are tangled into one hierarchy."
            ),
            files={
                "SummaryHtmlReport.java": SUMMARY_HTML,
                "SummaryTextReport.java": SUMMARY_TEXT,
                "DetailedHtmlReport.java": DETAILED_HTML,
                "DetailedTextReport.java": DETAILED_TEXT,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Pull the format into its own interface",
            role=StepRole.DECLARATION,
            lane="renderers",
            explanation=(
                "Formatting is one dimension, so give it its own interface. It offers "
                "primitive operations (a heading, a line) rather than whole reports; "
                "reports will combine them."
            ),
            files={"Renderer.java": RENDERER},
            teaches=("two-hierarchies", "primitive-operations"),
        ),
        StepSpec(
            title="One class per format",
            role=StepRole.IMPLEMENTATION,
            lane="renderers",
            explanation=(
                "HtmlRenderer and TextRenderer each implement the primitives. All the "
                "markup that was duplicated across report classes now lives in exactly "
                "one place per format."
            ),
            files={"HtmlRenderer.java": HTML_RENDERER, "TextRenderer.java": TEXT_RENDERER},
            teaches=("two-hierarchies",),
        ),
        StepSpec(
            title="The abstraction holds an implementation",
            role=StepRole.CONNECTION,
            lane="reports",
            explanation=(
                "Report keeps a Renderer and delegates every formatting detail to it. "
                "That reference is the bridge between the two hierarchies."
            ),
            files={"Report.java": REPORT},
            teaches=("composition",),
        ),
        StepSpec(
            title="Refined abstractions replace the combinations",
            role=StepRole.IMPLEMENTATION,
            lane="reports",
            explanation=(
                "SummaryReport and DetailedReport decide what to say; their renderer "
                "decides how it looks. The four combination classes are deleted. Two "
                "reports plus two formats is four classes either way, but a new format "
                "now costs one class, not two."
            ),
            files={
                "SummaryReport.java": SUMMARY_REPORT,
                "DetailedReport.java": DETAILED_REPORT,
            },
            remove=COMBINATIONS,
            teaches=("refined-abstractions", "linear-growth"),
        ),
        StepSpec(
            title="Mix and match at runtime",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "The dashboard pairs any report with any renderer when it runs: a "
                "summary in HTML for the web, a detailed text version for email. No "
                "class exists for either combination."
            ),
            files={"Dashboard.java": DASHBOARD},
            teaches=("runtime-choice",),
        ),
        StepSpec(
            title="Run it: the report delegates",
            role=StepRole.CLIENT,
            lane="reports",
            explanation=(
                "DetailedReport decides what goes into the report, then asks its "
                "renderer for each piece. It never sees a line of formatting."
            ),
            reveal=Reveal.TRACE,
            trace_upto=6,
            teaches=("composition", "primitive-operations"),
        ),
        StepSpec(
            title="Know what it is not",
            role=StepRole.PITFALL,
            lane="renderers",
            explanation=(
                "This shape (an object holding another behind an interface) is also "
                "Strategy and State. Bridge is the answer to two dimensions multiplying "
                "subclasses, usually designed up front. Adapter, by contrast, fixes a "
                "mismatch between classes that already exist."
            ),
            teaches=("designed-up-front", "same-shape"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="main", label="main()", type_name="Dashboard"),
            Actor(id="report", label="email : DetailedReport", type_name="DetailedReport"),
            Actor(id="renderer", label="renderer : TextRenderer", type_name="TextRenderer"),
        ),
        messages=(
            MessageSpec(
                "main",
                "report",
                "render(4, 10000)",
                at=("Dashboard.java", "email.render(4, 10000)"),
            ),
            MessageSpec(
                "report",
                "renderer",
                'heading("Sales in detail")',
                at=("DetailedReport.java", 'renderer.heading("Sales in detail")'),
            ),
            MessageSpec(
                "report",
                "renderer",
                'line("orders", "4")',
                at=("DetailedReport.java", 'renderer.line("orders"'),
            ),
            MessageSpec(
                "report",
                "renderer",
                'line("total", "10000c")',
                at=("DetailedReport.java", 'renderer.line("total"'),
            ),
            MessageSpec(
                "report",
                "renderer",
                'line("average", "2500c")',
                at=("DetailedReport.java", 'renderer.line("average"'),
            ),
            MessageSpec("report", "main", "the formatted report", kind="return"),
        ),
    ),
    expected_output=(
        "<h1>Sales</h1><p>total: 10000c</p>\n"
        "== Sales in detail == orders=4 total=10000c average=2500c\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/bridge",
    example_url="https://refactoring.guru/design-patterns/bridge/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Bridge, from p. 151 - the original "
        "formulation: decouple an abstraction from its implementation.",
    ],
)
