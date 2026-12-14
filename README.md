# Design Patterns Visualizer

A web app that builds a design pattern up **one step at a time**, so you can see
the shape of the implementation instead of reading three pages of prose about
it. Each click adds a box to the flow, explains why that step exists, shows the
Java as it stands at that moment, and updates a picture of the design: a class
diagram that grows with the code, or a sequence diagram of the program running.

The point is to get you to the practising part faster.

All 22 Gang of Four patterns are implemented, in the three families:

| Family | Patterns |
| --- | --- |
| Creational | Factory Method, Abstract Factory, Builder, Prototype, Singleton |
| Structural | Adapter, Bridge, Composite, Decorator, Facade, Flyweight, Proxy |
| Behavioral | Chain of Responsibility, Command, Iterator, Mediator, Memento, Observer, State, Strategy, Template Method, Visitor |

Every example is set in one domain of this project's own, an online store, so
the patterns can be compared side by side.

## How it works

Every step has a **role**: the kind of move it makes in the design. A role
always has the same colour, in every pattern, on everything the step touches:
its box in the flow, the diagram nodes it introduces, the lines it changes.

| Role | Meaning | Colour |
| --- | --- | --- |
| Declare | an interface, abstract class or abstract method | blue |
| Implement | a concrete class that fulfils a contract | butter yellow |
| Create | code that instantiates objects | green |
| Connect | a reference from one object to another | lavender |
| Entry point | the method callers use, which routes the work | teal |
| Protect | guards an invariant: access, immutability, threads | amber |
| Client | the calling side and top-level wiring | grey |
| Watch out | a pitfall, a trade-off, or the problem being solved | rose |

The vocabulary was fixed after surveying all 22 patterns, so every step in every
pattern maps to one role, and "the step that wires an object to its
collaborator" looks the same in Observer as in Decorator. The colour does some of
the remembering for you.

Beyond the colours, each walkthrough has:

- **The picture.** A class diagram derived from the step's own code (never drawn
  by hand). Boxes are coloured by what the type is: contracts blue, concrete
  classes yellow, the client grey. Patterns with parallel hierarchies get a
  "ladder": one column per hierarchy, each concrete class across from its partner.
  Edges are routed only through the gaps between boxes, so none crosses a class
  and none runs diagonally; every `uses`/`creates` arrow has its own label on its own
  line, and labels never overlap, or, on "Run it" steps, a sequence diagram with `loop`, `alt` and
  `opt` boxes, with the executing lines marked in the code.
- **Forks.** Where a pattern has real alternatives (double-checked locking,
  holder or enum), the step offers them side by side. The walkthrough continues
  with the recommended one; the others are there to compare, and they compile
  too.
- **Key facts.** A checklist of what you must not leave without knowing. Each
  fact is tied to the step that teaches it and ticks off as you go.
- **Related patterns**, with the one-line difference from each look-alike.

**Light and dark mode.** The switch (top right) defaults to your operating-system
setting, follows it live until you choose, then remembers your choice. Each role
keeps its hue in dark mode and only changes depth. `tests/test_theme.py` parses
the real stylesheet and holds every text colour to WCAG AA (4.5:1) on every role
colour in both themes, and holds diagram strokes to the non-text minimum (3:1),
with what a step just added always stronger than what was already there.

## Run it locally

```bash
python3 -m venv .venv                     # if you don't already have one
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app --reload --port 8010
```

Then open <http://127.0.0.1:8010>.

Keyboard: `←` / `→` to step, `R` to reset. `#singleton/4` links straight to a step.

## Tests

The tests and linter need the development set on top of the runtime one:

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest              # unit, API, theme and attribution tests
.venv/bin/python -m pytest -m javac     # compiles every Java snippet with a real JDK
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

The `javac` suite is the interesting one. Every step stores the *complete*
program as it stands after that step, so every step, and every fork option, is
compiled with `javac -Xlint:all` and must produce no errors **and no warnings**.
Each final program is then run, and its output must match the pattern's
`expected_output` exactly, which proves the runtime claims the walkthrough makes.
Nothing in the walkthrough can claim something the compiler or the JVM disagrees
with. It is skipped automatically when no JDK is on `PATH`.

The other tests run over the whole registry, so they cover each new pattern the
moment it is registered: every fact is taught by some step, every step teaches
something, every trace message points at a line that really makes that call,
every type appears in its diagram, every Java line fits the code panel.

## Project layout

```
app/
  catalog.py          the 22 patterns, so related-pattern links resolve before they exist
  schemas.py          the content model; integrity rules fail a bad pattern at import
  engine/
    authoring.py      StepSpec / OptionSpec / TraceSpec -> a validated Pattern
    java_structure.py derives class diagrams from the Java itself
    layout.py         lanes become columns, contracts sit above implementations
  patterns/           content only: prose, facts, and the Java each step changes
    creational/       one module per pattern, listed in the family's PATTERNS
    structural/
    behavioral/
  registry.py         the only module that knows which patterns exist
  main.py             FastAPI routes
  templates/          the single page
  static/js/          generic renderers: timeline, stage, graph, sequence, code, facts
tests/
```

### Adding a pattern

1. Write `app/patterns/<family>/<name>.py` calling `build_pattern(...)`. Each `StepSpec`
   names only the Java files that step adds or changes. A fork step lists
   `OptionSpec`s instead and marks one `recommended`. A `TraceSpec` describes
   the runtime story, pointing at code by a snippet rather than a line number.
   For patterns with parallel hierarchies, declare `lanes` and pin each type to
   one with `type_lanes`.
2. Add it to `PATTERNS` in `app/patterns/<family>/__init__.py`, in catalogue
   order.

That is the whole job: no HTML, CSS or JavaScript. The engine accumulates the
snapshots, diffs them for highlights, derives and lays out the diagrams, and
resolves the trace's snippets to line numbers (failing if one is missing or
ambiguous). The registry-wide tests and the `javac` suite start covering the
new pattern immediately.

The one picture not derived from code is a pattern's state diagram (used by
State). It is described as data, and a test checks every arrow against the
transitions in the Java, and every transition in the Java against the arrows.

## API

| Route | Returns |
| --- | --- |
| `GET /` | the page |
| `GET /api/patterns` | every pattern as `{id, name, category, intent, step_count}` |
| `GET /api/patterns/{id}` | the full pattern: steps, files, diagrams, forks, trace, facts (404 lists the valid ids) |
| `GET /api/roles` | role → label and meaning, so the legend can't drift from the Python enum |
| `GET /health` | `{"status": "ok"}` |

Interactive API docs are at `/docs`.

## Deploy it

The app is one Python process serving both the API and the static page, so
anything that runs a container or a Python web service will host it.

**Render** (recommended) — free, connects to GitHub, redeploys on push:

1. Push this repo to GitHub.
2. Render → **New** → **Web Service** → pick the repo.
3. Runtime **Python**, build `pip install -r requirements.txt`,
   start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
4. You get `https://<name>.onrender.com`.

The free tier sleeps after ~15 minutes idle, so the first visit afterwards takes
roughly 30 seconds to wake. Everything after that is instant.

**Hugging Face Spaces** — free and does *not* sleep, which makes it the better
choice if you are sharing the link around. Create a Space with the **Docker**
SDK, push this repo, and add `app_port: 8000` to the Space's `README.md`
frontmatter. The included `Dockerfile` needs no changes.

**Fly.io / Railway** also work from the same `Dockerfile`:

```bash
docker build -t patterns . && docker run -p 8010:8000 patterns
```

Vercel and Netlify are a poor fit here — they would need a serverless adapter
for no benefit.

## Attribution and content use

This app is safe to deploy publicly. Nothing in it is copied from
refactoring.guru.

**What the site's policies actually allow.** Their
[content usage policy](https://refactoring.guru/content-usage-policy) permits
citing their text "as long as it's not a substantial part of the cited article"
and using "up to 10 illustrations ... in total for all of your publications",
in both cases on condition that you hyperlink to the specific page the material
came from. Their [terms](https://refactoring.guru/terms) add no reuse grant.
Notably, **no licence is stated anywhere for the code examples on the website**:
the CC BY-NC-ND 4.0 licence in their [eBook licence](https://refactoring.guru/ebook-license)
covers only the source files shipped with the purchased ebook, not the site. So
their site code is simply all-rights-reserved and cannot be copied or adapted.

**How this project stays inside that.**

| | |
| --- | --- |
| Illustrations | **None used.** Zero of the permitted 10. The flowchart is drawn in CSS from our own data; the app bundles no image files, which `tests/test_attribution.py` enforces. |
| Prose | **None reproduced.** Every `intent`, `when_to_use`, `pitfalls` and step explanation is written for this project. The canonical definition is credited to the Gang of Four, who originated it, rather than paraphrased from the site. |
| Java code | **Written for this project.** Its own example domain (Singleton uses an `AppConfig` registry, not the `Database`/`Singleton` classes in the source's pseudocode and Java), fields, constructor and comments. The idioms themselves — double-checked locking, the static holder, the enum singleton — are decades-old published techniques from *Effective Java* and the Java memory model literature, not that site's invention, and are cited as such. |
| Attribution | Each pattern carries a hyperlink to the **specific** page it was cross-checked against, rendered in the UI under **Sources**. A registry-wide test rejects a bare-domain link. |
| Link-out | Each pattern may also link to the source's own Java walkthrough (`example_url`), as a plain outbound link so readers can compare. A link reproduces nothing, and a validator requires it to sit under the cited `reference_url`. |

Facts and ideas — that a singleton needs a private constructor, that DCL needs
`volatile` — are not copyrightable; only a particular expression of them is. This
project reuses the facts and writes its own expression.

If you later add their illustrations, or quote their prose directly, revisit
this: the 10-illustration cap is cumulative across everything you publish, and
anything beyond it needs an email to support@refactoring.guru.

## Sources

Pattern content is cross-checked against
[refactoring.guru](https://refactoring.guru/design-patterns/singleton) and
grounded in the primary literature:

- Gamma, Helm, Johnson & Vlissides, *Design Patterns* (1994), Singleton, from p. 127.
- Bloch, *Effective Java*, 3rd ed. (2018), items 3 and 83.
- Goetz et al., *Java Concurrency in Practice* (2006), section 16.2.

Each pattern lists its own sources in the UI.
