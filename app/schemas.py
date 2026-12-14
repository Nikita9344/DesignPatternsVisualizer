"""Data models for patterns and their step-by-step flows.

These models are pure data: they know nothing about HTTP or about how the
frontend draws them. They are the contract between ``app.patterns`` (content),
``app.engine`` (which derives diagrams from the content) and ``app.main``
(transport).

Integrity rules (references that must resolve, numbering that must be
contiguous) are enforced here, so a malformed pattern fails at import time.
Teaching-quality rules (every fact taught, every program runs) live in the
test suite.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Literal, NamedTuple, Optional

from pydantic import BaseModel, Field, computed_field, field_validator, model_validator

from app.catalog import CATALOG_BY_ID

SLUG_RE = re.compile(r"^[a-z][a-z0-9-]*$")
JAVA_FILE_RE = re.compile(r"^[A-Z]\w*\.java$")


class StepRole(str, Enum):
    """The kind of move a step makes in the design.

    The role drives the colour of everything the step touches: its box, the
    diagram nodes it introduces, the code lines it changes. Roles are shared by
    every pattern on purpose, so a colour always means the same kind of move.
    """

    DECLARATION = "declaration"
    IMPLEMENTATION = "implementation"
    CREATION = "creation"
    CONNECTION = "connection"
    ACCESS = "access"
    PROTECTION = "protection"
    CLIENT = "client"
    PITFALL = "pitfall"


class RoleInfo(NamedTuple):
    label: str
    meaning: str


ROLE_INFO: dict[StepRole, RoleInfo] = {
    StepRole.DECLARATION: RoleInfo(
        "Declare", "An interface, abstract class or abstract method"
    ),
    StepRole.IMPLEMENTATION: RoleInfo(
        "Implement", "A concrete class, usually fulfilling a contract"
    ),
    StepRole.CREATION: RoleInfo("Create", "Code that instantiates objects"),
    StepRole.CONNECTION: RoleInfo("Connect", "A reference from one object to another"),
    StepRole.ACCESS: RoleInfo("Entry point", "The method callers use, which routes the work"),
    StepRole.PROTECTION: RoleInfo(
        "Protect", "Guards an invariant: access, immutability, threads"
    ),
    StepRole.CLIENT: RoleInfo("Client", "The calling side and top-level wiring"),
    StepRole.PITFALL: RoleInfo(
        "Watch out", "A pitfall, a trade-off, or the problem being solved"
    ),
}


class Category(str, Enum):
    """The Gang of Four pattern families."""

    CREATIONAL = "creational"
    STRUCTURAL = "structural"
    BEHAVIORAL = "behavioral"


class Reveal(str, Enum):
    """Which picture a step advances on the stage."""

    STRUCTURE = "structure"
    TRACE = "trace"
    STATES = "states"


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


# --------------------------------------------------------------------------
# Code
# --------------------------------------------------------------------------


class JavaFile(BaseModel):
    """One Java source file as it stands after a step."""

    name: str = Field(description="File name, e.g. 'AppConfig.java'.")
    source: str = Field(min_length=1)
    changed_lines: list[int] = Field(
        default_factory=list, description="1-based lines this step added or changed."
    )

    @field_validator("name")
    @classmethod
    def _java_file_name(cls, value: str) -> str:
        if not JAVA_FILE_RE.match(value):
            raise ValueError(f"{value!r} is not a Java file name like 'Order.java'")
        return value

    @field_validator("source")
    @classmethod
    def _source_not_blank(cls, value: str) -> str:
        return _not_blank(value)

    @model_validator(mode="after")
    def _changed_lines_in_range(self) -> JavaFile:
        line_count = len(self.source.splitlines())
        for line in self.changed_lines:
            if not 1 <= line <= line_count:
                raise ValueError(
                    f"changed line {line} is outside {self.name} ({line_count} lines)"
                )
        return self


def _check_files(files: list[JavaFile], owner: str) -> None:
    if not files:
        raise ValueError(f"{owner} has no Java files")
    names = [file.name for file in files]
    if len(names) != len(set(names)):
        raise ValueError(f"{owner} lists a file twice: {names}")


# --------------------------------------------------------------------------
# Diagrams
# --------------------------------------------------------------------------


class NodeKind(str, Enum):
    INTERFACE = "interface"
    ABSTRACT = "abstract"
    CLASS = "class"
    ENUM = "enum"
    STATE = "state"


class EdgeKind(str, Enum):
    IMPLEMENTS = "implements"
    EXTENDS = "extends"
    HAS = "has"
    HAS_MANY = "has_many"
    CREATES = "creates"
    USES = "uses"
    TRANSITION = "transition"


class Member(BaseModel):
    """One line in a class box, already rendered in UML style."""

    text: str
    is_static: bool = False
    is_abstract: bool = False
    is_new: bool = False


class GraphNode(BaseModel):
    id: str
    label: str
    kind: NodeKind
    col: int = Field(ge=0)
    row: int = Field(ge=0)
    role: StepRole = Field(description="What kind of type this is: contract, class or client.")
    members: list[Member] = Field(default_factory=list)
    is_new: bool = False


class GraphEdge(BaseModel):
    source: str
    target: str
    kind: EdgeKind
    label: str = ""
    is_new: bool = False


class Lane(BaseModel):
    id: str
    title: str

    @field_validator("id")
    @classmethod
    def _slug(cls, value: str) -> str:
        if not SLUG_RE.match(value):
            raise ValueError(f"lane id {value!r} must be a lowercase slug")
        return value


class LaneBand(BaseModel):
    """A lane's horizontal extent in a diagram's column grid."""

    title: str
    first_col: int = Field(ge=0)
    span: int = Field(ge=1)


class Graph(BaseModel):
    """Nodes on an integer grid plus typed edges. The client turns cells into pixels."""

    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    lanes: list[LaneBand] = Field(default_factory=list)
    row_labels: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent(self) -> Graph:
        ids = [node.id for node in self.nodes]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate node ids: {ids}")
        cells = [(node.col, node.row) for node in self.nodes]
        if len(cells) != len(set(cells)):
            raise ValueError(f"two nodes share a grid cell: {cells}")
        known = set(ids)
        for edge in self.edges:
            if edge.source not in known or edge.target not in known:
                raise ValueError(f"edge {edge.source}->{edge.target} names an unknown node")
        return self


# --------------------------------------------------------------------------
# Steps
# --------------------------------------------------------------------------


class Option(BaseModel):
    """One branch of an either-or step."""

    key: str
    title: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    files: list[JavaFile]
    structure: Graph
    recommended: bool = False

    @field_validator("key")
    @classmethod
    def _slug(cls, value: str) -> str:
        if not SLUG_RE.match(value):
            raise ValueError(f"option key {value!r} must be a lowercase slug")
        return value

    @model_validator(mode="after")
    def _files(self) -> Option:
        _check_files(self.files, f"option {self.key!r}")
        return self


class Step(BaseModel):
    """One box in a pattern's flow."""

    index: int = Field(ge=1, description="1-based position in the flow.")
    title: str = Field(min_length=1)
    role: StepRole
    explanation: str = Field(min_length=1)
    lane: Optional[str] = None
    files: list[JavaFile] = Field(
        description="Full snapshot of the main path after this step."
    )
    structure: Graph = Field(description="Class diagram derived from `files`.")
    options: list[Option] = Field(default_factory=list)
    reveal: Reveal = Reveal.STRUCTURE
    trace_upto: int = Field(default=0, ge=0, description="Trace messages visible so far.")
    teaches: list[str] = Field(default_factory=list)

    @field_validator("title", "explanation")
    @classmethod
    def _text(cls, value: str) -> str:
        return _not_blank(value)

    @model_validator(mode="after")
    def _shape(self) -> Step:
        _check_files(self.files, f"step {self.index}")
        if self.options:
            if len(self.options) < 2:
                raise ValueError(f"step {self.index}: a fork needs at least two options")
            keys = [option.key for option in self.options]
            if len(keys) != len(set(keys)):
                raise ValueError(f"step {self.index}: duplicate option keys {keys}")
            recommended = [option for option in self.options if option.recommended]
            if len(recommended) != 1:
                raise ValueError(f"step {self.index}: exactly one option must be recommended")
            if recommended[0].files != self.files:
                raise ValueError(
                    f"step {self.index}: the main path must continue from the "
                    "recommended option"
                )
        return self


# --------------------------------------------------------------------------
# Runtime trace
# --------------------------------------------------------------------------


class Actor(BaseModel):
    """A lifeline in the sequence diagram: an object or a class at runtime."""

    id: str
    label: str = Field(min_length=1)
    type_name: str = Field(description="The Java type this actor is an instance of.")


class CodeRef(BaseModel):
    file: str
    line: int = Field(ge=1)


class Message(BaseModel):
    source: str
    target: str
    label: str = Field(min_length=1)
    kind: Literal["call", "return", "create", "self"] = "call"
    note: str = ""
    code_ref: Optional[CodeRef] = None


class Fragment(BaseModel):
    """A UML combined fragment drawn around a run of messages."""

    kind: Literal["loop", "alt", "opt"]
    label: str = Field(min_length=1)
    first: int = Field(ge=0, description="Index of the first message inside (inclusive).")
    last: int = Field(ge=0, description="Index of the last message inside (inclusive).")


class Trace(BaseModel):
    actors: list[Actor] = Field(min_length=1)
    messages: list[Message] = Field(min_length=1)
    fragments: list[Fragment] = Field(default_factory=list)

    @model_validator(mode="after")
    def _references(self) -> Trace:
        ids = [actor.id for actor in self.actors]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate actor ids: {ids}")
        for position, message in enumerate(self.messages):
            for end in (message.source, message.target):
                if end not in ids:
                    raise ValueError(f"message {position} names unknown actor {end!r}")
        for fragment in self.fragments:
            if not fragment.first <= fragment.last < len(self.messages):
                raise ValueError(f"fragment {fragment.label!r} spans invalid messages")
        return self


# --------------------------------------------------------------------------
# Pattern
# --------------------------------------------------------------------------


class Fact(BaseModel):
    """Something a learner must not leave without knowing."""

    id: str
    text: str = Field(min_length=1)

    @field_validator("id")
    @classmethod
    def _slug(cls, value: str) -> str:
        if not SLUG_RE.match(value):
            raise ValueError(f"fact id {value!r} must be a lowercase slug")
        return value


class Related(BaseModel):
    """Another pattern worth knowing alongside this one, and how they differ."""

    pattern_id: str
    distinction: str = Field(min_length=1)

    @field_validator("pattern_id")
    @classmethod
    def _in_catalog(cls, value: str) -> str:
        if value not in CATALOG_BY_ID:
            raise ValueError(f"{value!r} is not in the pattern catalogue")
        return value

    @computed_field  # type: ignore[prop-decorator]
    @property
    def name(self) -> str:
        """Display name, from the catalogue, so it works before the pattern is built."""
        return CATALOG_BY_ID[self.pattern_id].name


class Pattern(BaseModel):
    """A design pattern and everything needed to teach it."""

    id: str = Field(description="URL slug, e.g. 'singleton'.")
    name: str = Field(min_length=1)
    category: Category
    intent: str = Field(min_length=1, description="One-line definition.")
    when_to_use: list[str] = Field(min_length=1)
    pitfalls: list[str] = Field(default_factory=list)
    lanes: list[Lane] = Field(default_factory=list)
    facts: list[Fact] = Field(min_length=1)
    related: list[Related] = Field(default_factory=list)
    steps: list[Step] = Field(min_length=1)
    trace: Optional[Trace] = None
    state_machine: Optional[Graph] = None
    expected_output: str = Field(
        min_length=1, description="Exactly what the final program prints when run."
    )
    reference_url: str = Field(
        min_length=1,
        description=(
            "Hyperlink to the page this pattern was cross-checked against. "
            "Shown in the UI, which is how refactoring.guru's content usage "
            "policy asks for their material to be credited."
        ),
    )
    example_url: Optional[str] = Field(
        default=None,
        description=(
            "Link to the same source's own Java walkthrough, offered as an "
            "outbound 'compare with theirs' link. A link only: nothing from it "
            "is reproduced."
        ),
    )
    further_reading: list[str] = Field(
        default_factory=list,
        description="Plain-text citations of the primary literature for this pattern.",
    )

    @field_validator("id")
    @classmethod
    def _slug(cls, value: str) -> str:
        if not SLUG_RE.match(value):
            raise ValueError(f"id {value!r} must be a lowercase slug")
        return value

    @model_validator(mode="after")
    def _example_belongs_to_the_cited_source(self) -> Pattern:
        if self.example_url and not self.example_url.startswith(self.reference_url):
            raise ValueError(
                f"example_url of {self.id!r} must sit under its reference_url "
                f"({self.reference_url})"
            )
        return self

    @model_validator(mode="after")
    def _steps_are_contiguous(self) -> Pattern:
        expected = list(range(1, len(self.steps) + 1))
        actual = [step.index for step in self.steps]
        if actual != expected:
            raise ValueError(f"steps of {self.id!r} must be numbered {expected}, got {actual}")
        return self

    @model_validator(mode="after")
    def _lanes_resolve(self) -> Pattern:
        lane_ids = [lane.id for lane in self.lanes]
        if len(lane_ids) != len(set(lane_ids)):
            raise ValueError(f"{self.id!r} declares a lane twice: {lane_ids}")
        for step in self.steps:
            if self.lanes and step.lane not in lane_ids:
                raise ValueError(
                    f"{self.id!r} step {step.index} must name one of the lanes {lane_ids}"
                )
            if not self.lanes and step.lane is not None:
                raise ValueError(f"{self.id!r} step {step.index} names a lane but none exist")
        return self

    @model_validator(mode="after")
    def _facts_resolve(self) -> Pattern:
        fact_ids = [fact.id for fact in self.facts]
        if len(fact_ids) != len(set(fact_ids)):
            raise ValueError(f"{self.id!r} declares a fact twice: {fact_ids}")
        for step in self.steps:
            unknown = set(step.teaches) - set(fact_ids)
            if unknown:
                raise ValueError(f"{self.id!r} step {step.index} teaches unknown {unknown}")
        return self

    @model_validator(mode="after")
    def _trace_reveals_in_order(self) -> Pattern:
        uses_trace = any(step.reveal is Reveal.TRACE for step in self.steps)
        if uses_trace and self.trace is None:
            raise ValueError(f"{self.id!r} has trace steps but no trace")
        if self.trace is None:
            return self
        previous = 0
        for step in self.steps:
            if step.trace_upto < previous:
                raise ValueError(f"{self.id!r} step {step.index} hides trace messages again")
            if step.reveal is Reveal.TRACE and step.trace_upto <= previous:
                raise ValueError(f"{self.id!r} step {step.index} reveals no new messages")
            if step.trace_upto > len(self.trace.messages):
                raise ValueError(f"{self.id!r} step {step.index} reveals past the trace")
            previous = step.trace_upto
        if previous != len(self.trace.messages):
            raise ValueError(f"{self.id!r} never reveals the whole trace")
        return self

    @model_validator(mode="after")
    def _state_machine_present(self) -> Pattern:
        if any(step.reveal is Reveal.STATES for step in self.steps) and not self.state_machine:
            raise ValueError(f"{self.id!r} has state steps but no state machine")
        return self

    @model_validator(mode="after")
    def _related_is_not_self(self) -> Pattern:
        if any(related.pattern_id == self.id for related in self.related):
            raise ValueError(f"{self.id!r} lists itself as related")
        return self


class PatternSummary(BaseModel):
    """The lightweight shape used to build the tab bar."""

    id: str
    name: str
    category: Category
    intent: str
    step_count: int

    @classmethod
    def from_pattern(cls, pattern: Pattern) -> PatternSummary:
        return cls(
            id=pattern.id,
            name=pattern.name,
            category=pattern.category,
            intent=pattern.intent,
            step_count=len(pattern.steps),
        )
