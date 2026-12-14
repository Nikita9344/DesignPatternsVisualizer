"""The Proxy pattern, refactored into place one step at a time.

Content is cross-checked against https://refactoring.guru/design-patterns/proxy
and grounded in the Gang of Four's original formulation. The example domain (a
caching, lazily created stand-in for a slow remote product catalogue) is this
project's own.
"""

from __future__ import annotations

from app.engine.authoring import MessageSpec, OptionSpec, StepSpec, TraceSpec, build_pattern
from app.schemas import Actor, Category, Fact, Fragment, Lane, Related, Reveal, StepRole

CATALOGUE = """\
public interface Catalogue {

    String details(String sku);
}
"""

REMOTE_CATALOGUE = """\
// Stands in for a slow remote service that we do not own.
public class RemoteCatalogue implements Catalogue {

    private static int calls;

    @Override
    public String details(String sku) {
        calls++;
        return sku + ": 350 ml ceramic mug";
    }

    public static int calls() {
        return calls;
    }
}
"""

PAGE_PROBLEM = """\
public class ProductPage {

    // Tied to the concrete service: every view is a slow
    // remote call, and there is nowhere to slot in a cache.
    private final RemoteCatalogue catalogue =
        new RemoteCatalogue();

    public String show(String sku) {
        return catalogue.details(sku);
    }
}
"""

PAGE = """\
public class ProductPage {

    private final Catalogue catalogue;

    public ProductPage(Catalogue catalogue) {
        this.catalogue = catalogue;
    }

    public String show(String sku) {
        return catalogue.details(sku);
    }
}
"""

LAZY_PROXY = """\
import java.util.HashMap;
import java.util.Map;

public class CachingCatalogue implements Catalogue {

    private final Map<String, String> cache = new HashMap<>();
    private Catalogue remote;

    // Same interface as the real service. The proxy creates
    // the service only when first needed, and caches answers.
    @Override
    public String details(String sku) {
        String cached = cache.get(sku);
        if (cached != null) {
            return cached;
        }
        if (remote == null) {
            remote = new RemoteCatalogue();
        }
        String fresh = remote.details(sku);
        cache.put(sku, fresh);
        return fresh;
    }
}
"""

INJECTED_PROXY = """\
import java.util.HashMap;
import java.util.Map;

public class CachingCatalogue implements Catalogue {

    private final Map<String, String> cache = new HashMap<>();
    private final Catalogue remote;

    // The client hands the service in, so the proxy only
    // caches; it no longer controls when the service exists.
    public CachingCatalogue(Catalogue remote) {
        this.remote = remote;
    }

    @Override
    public String details(String sku) {
        return cache.computeIfAbsent(sku, remote::details);
    }
}
"""

SHOP = """\
public class Shop {

    public static void main(String[] args) {
        Catalogue catalogue = new CachingCatalogue();
        ProductPage page = new ProductPage(catalogue);
        for (int view = 0; view < 3; view++) {
            System.out.println(page.show("MUG-1"));
        }
        int calls = RemoteCatalogue.calls();
        System.out.println("remote calls: " + calls);
    }
}
"""

PAGE_CALL = ("ProductPage.java", "return catalogue.details(sku);")

PROXY = build_pattern(
    id="proxy",
    name="Proxy",
    category=Category.STRUCTURAL,
    intent=(
        "Stand in for another object behind the same interface, to control access to "
        "it: create it lazily, cache it, guard it or log it."
    ),
    when_to_use=[
        "A service is expensive to create or slow to call, and you want it created "
        "lazily or its answers cached.",
        "Access to a service needs checking, logging or counting, without changing the "
        "service or its callers.",
        "The service is third-party or final, so the extra behaviour cannot go inside it.",
        "The service lives on another machine, and callers should be able to use it as "
        "if it were local.",
    ],
    pitfalls=[
        "A cache can serve stale answers; decide how and when entries expire.",
        "Every proxy is one more class, and one more hop that can add latency.",
        "If clients depend on the concrete service class, a proxy cannot be slotted in "
        "without changing them first.",
    ],
    lanes=[
        Lane(id="client", title="Client"),
        Lane(id="proxy", title="Proxy"),
        Lane(id="service", title="Service"),
    ],
    type_lanes={
        "ProductPage": "client",
        "Shop": "client",
        "CachingCatalogue": "proxy",
        "Catalogue": "service",
        "RemoteCatalogue": "service",
    },
    facts=[
        Fact(
            id="the-problem",
            text="When clients depend on a concrete service, there is nowhere to add "
            "caching, lazy loading or access control.",
        ),
        Fact(
            id="needs-a-seam",
            text="Clients must depend on the service's interface, not its class, for a "
            "proxy to slot in.",
        ),
        Fact(
            id="same-interface",
            text="A proxy implements exactly the same interface as the real service, so "
            "clients cannot tell them apart.",
        ),
        Fact(
            id="controls-access",
            text="It does its own work before or after passing the request on: caching, "
            "lazy creation, checks, logging.",
        ),
        Fact(
            id="manages-lifecycle",
            text="A proxy usually creates and manages its service itself, often lazily "
            "on first use, and can answer even when the service is not ready or not "
            "available.",
        ),
        Fact(
            id="kinds",
            text="Common kinds: virtual (lazy), caching, protection (access control), "
            "remote, logging, and smart references (free the service once no client uses "
            "it).",
        ),
        Fact(
            id="plan-b",
            text="With no interface to implement, a proxy can subclass the service, "
            "unless that class is final.",
        ),
        Fact(
            id="staleness-latency",
            text="Caching can serve stale data, and the extra layer can add latency.",
        ),
        Fact(
            id="vs-decorator",
            text="A decorator stack is built by the client; a proxy typically controls "
            "its own service's lifecycle.",
        ),
    ],
    related=[
        Related(
            pattern_id="decorator",
            distinction="Same structure, different intent: decorators are stacked by "
            "the client to add behaviour; a proxy controls access to its service.",
        ),
        Related(
            pattern_id="adapter",
            distinction="Adapter offers a different interface. A proxy offers exactly "
            "the same one.",
        ),
        Related(
            pattern_id="facade",
            distinction="Both stand in front of something complex, but a facade offers "
            "a new interface; a proxy keeps the service's.",
        ),
    ],
    steps=[
        StepSpec(
            title="The problem: no seam to slot anything in",
            role=StepRole.PITFALL,
            lane="client",
            explanation=(
                "The catalogue service is slow, and the product page calls it on every "
                "single view. The library does define a Catalogue interface, but the "
                "page is tied to the concrete RemoteCatalogue, so there is nowhere to "
                "put a cache without editing code we do not own."
            ),
            files={
                "Catalogue.java": CATALOGUE,
                "RemoteCatalogue.java": REMOTE_CATALOGUE,
                "ProductPage.java": PAGE_PROBLEM,
            },
            teaches=("the-problem",),
        ),
        StepSpec(
            title="Depend on the interface",
            role=StepRole.CONNECTION,
            lane="client",
            explanation=(
                "The page now receives any Catalogue. Nothing else changes yet, but this "
                "is the seam that lets a stand-in take the real service's place."
            ),
            files={"ProductPage.java": PAGE},
            teaches=("needs-a-seam",),
        ),
        StepSpec(
            title="A stand-in with the same interface",
            role=StepRole.IMPLEMENTATION,
            lane="proxy",
            explanation=(
                "CachingCatalogue is a Catalogue too. It answers from its cache when it "
                "can and passes the request on when it cannot. The walkthrough continues "
                "with a proxy that also creates the service itself, lazily."
            ),
            options=(
                OptionSpec(
                    key="lazy",
                    title="Creates the service lazily",
                    explanation=(
                        "The proxy builds RemoteCatalogue on the first cache miss and "
                        "never before: a virtual proxy and a caching proxy in one. It "
                        "controls the service's whole lifecycle."
                    ),
                    files={"CachingCatalogue.java": LAZY_PROXY},
                    recommended=True,
                ),
                OptionSpec(
                    key="injected",
                    title="Is handed the service",
                    explanation=(
                        "The client passes a ready-made service in. Simpler and easier "
                        "to test, but the proxy now only caches; the client decides when "
                        "the expensive service is created."
                    ),
                    files={"CachingCatalogue.java": INJECTED_PROXY},
                ),
            ),
            teaches=("same-interface", "controls-access", "manages-lifecycle"),
        ),
        StepSpec(
            title="Hand the page a proxy",
            role=StepRole.CLIENT,
            lane="client",
            explanation=(
                "The page cannot tell it got a proxy instead of the real thing. Three "
                "views of the same product, and the program reports how many times the "
                "remote service was actually called: once."
            ),
            files={"Shop.java": SHOP},
            teaches=("same-interface", "controls-access"),
        ),
        StepSpec(
            title="Run it: the first view reaches the service",
            role=StepRole.CLIENT,
            lane="proxy",
            explanation=(
                "Nothing is cached and no service exists yet, so the proxy creates "
                "RemoteCatalogue, asks it, keeps the answer, and returns it."
            ),
            reveal=Reveal.TRACE,
            trace_upto=5,
            teaches=("manages-lifecycle", "controls-access"),
        ),
        StepSpec(
            title="Run it: later views never leave the proxy",
            role=StepRole.CLIENT,
            lane="proxy",
            explanation=(
                "The second and third views are answered from the cache. The remote "
                "service is not called again, which is why the program prints `remote "
                "calls: 1`."
            ),
            reveal=Reveal.TRACE,
            trace_upto=7,
            teaches=("controls-access",),
        ),
        StepSpec(
            title="Know its kinds and its costs",
            role=StepRole.PITFALL,
            lane="proxy",
            explanation=(
                "The same shape serves lazy creation, caching, access checks, remote "
                "calls and logging. Caches go stale, and each hop adds latency. Without "
                "an interface, a proxy can subclass the service instead, unless it is "
                "final. Decorator looks identical, but the client builds that stack."
            ),
            teaches=("kinds", "staleness-latency", "plan-b", "vs-decorator"),
        ),
    ],
    trace=TraceSpec(
        actors=(
            Actor(id="page", label="page : ProductPage", type_name="ProductPage"),
            Actor(
                id="proxy", label="catalogue : CachingCatalogue", type_name="CachingCatalogue"
            ),
            Actor(id="remote", label="remote : RemoteCatalogue", type_name="RemoteCatalogue"),
        ),
        messages=(
            MessageSpec("page", "proxy", 'details("MUG-1")', note="first view", at=PAGE_CALL),
            MessageSpec(
                "proxy",
                "remote",
                "new RemoteCatalogue()",
                kind="create",
                note="created lazily",
                at=("CachingCatalogue.java", "remote = new RemoteCatalogue();"),
            ),
            MessageSpec(
                "proxy",
                "remote",
                'details("MUG-1")',
                at=("CachingCatalogue.java", "String fresh = remote.details(sku);"),
            ),
            MessageSpec("remote", "proxy", "the details", kind="return"),
            MessageSpec("proxy", "page", "the details", kind="return", note="now cached"),
            MessageSpec("page", "proxy", 'details("MUG-1")', note="second view", at=PAGE_CALL),
            MessageSpec(
                "proxy",
                "page",
                "the cached details",
                kind="return",
                note="the service is not called",
            ),
        ),
        fragments=(Fragment(kind="opt", label="not cached yet", first=1, last=3),),
    ),
    expected_output=(
        "MUG-1: 350 ml ceramic mug\n"
        "MUG-1: 350 ml ceramic mug\n"
        "MUG-1: 350 ml ceramic mug\n"
        "remote calls: 1\n"
    ),
    reference_url="https://refactoring.guru/design-patterns/proxy",
    example_url="https://refactoring.guru/design-patterns/proxy/java/example",
    further_reading=[
        "Gamma, Helm, Johnson & Vlissides, Design Patterns: Elements of Reusable "
        "Object-Oriented Software (1994), Proxy, from p. 207 - the original formulation, "
        "with virtual, protection and remote proxies.",
    ],
)
