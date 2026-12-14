"""The authoring API every pattern module uses.

A pattern module describes each step only by the Java files it adds or
changes. ``build_pattern`` turns that into a validated ``Pattern``:

* accumulates full per-step snapshots (and one per fork option);
* diffs each file against the previous step, so highlights cannot drift;
* derives each step's class diagram from its code and lays it out;
* resolves trace code references from a snippet to a line number, failing if
  the snippet is missing or ambiguous.
"""

from __future__ import annotations

import difflib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from app.engine.java_structure import TypeInfo, parse_type, relations
from app.engine.layout import Cell, place
from app.schemas import (
    Actor,
    CodeRef,
    Fragment,
    Graph,
    GraphEdge,
    GraphNode,
    JavaFile,
    Lane,
    Member,
    Message,
    NodeKind,
    Option,
    Pattern,
    Reveal,
    Step,
    StepRole,
    Trace,
)

Snapshot = dict[str, str]


@dataclass(frozen=True)
class OptionSpec:
    """One branch of a fork, described by the files it changes."""

    key: str
    title: str
    explanation: str
    files: Mapping[str, str] = field(default_factory=dict)
    remove: tuple[str, ...] = ()
    recommended: bool = False


@dataclass(frozen=True)
class StepSpec:
    """One step, described by the files it changes (or by its fork options)."""

    title: str
    role: StepRole
    explanation: str
    files: Mapping[str, str] = field(default_factory=dict)
    remove: tuple[str, ...] = ()
    lane: Optional[str] = None
    options: tuple[OptionSpec, ...] = ()
    reveal: Reveal = Reveal.STRUCTURE
    trace_upto: int = 0
    teaches: tuple[str, ...] = ()


@dataclass(frozen=True)
class MessageSpec:
    """A trace message; ``at`` is (file, a snippet unique to the line it runs)."""

    source: str
    target: str
    label: str
    kind: Literal["call", "return", "create", "self"] = "call"
    note: str = ""
    at: Optional[tuple[str, str]] = None


@dataclass(frozen=True)
class TraceSpec:
    actors: tuple[Actor, ...]
    messages: tuple[MessageSpec, ...]
    fragments: tuple[Fragment, ...] = ()


class AuthoringError(ValueError):
    """Pattern content that cannot be turned into a consistent walkthrough."""


# --------------------------------------------------------------------------
# Snapshots and diffs
# --------------------------------------------------------------------------


def changed_lines(previous: str, current: str) -> list[int]:
    """Return the 1-based lines of ``current`` that ``previous`` did not have."""
    matcher = difflib.SequenceMatcher(None, previous.splitlines(), current.splitlines())
    lines: list[int] = []
    for tag, _i1, _i2, j1, j2 in matcher.get_opcodes():
        if tag in ("insert", "replace"):
            lines.extend(range(j1 + 1, j2 + 1))
    return lines


def _apply(base: Snapshot, files: Mapping[str, str], remove: Sequence[str]) -> Snapshot:
    snapshot = dict(base)
    for name in remove:
        if name not in snapshot:
            raise AuthoringError(f"cannot remove {name}: it does not exist yet")
        del snapshot[name]
    snapshot.update(files)
    return snapshot


def _java_files(previous: Snapshot, snapshot: Snapshot) -> list[JavaFile]:
    return [
        JavaFile(
            name=name,
            source=source,
            changed_lines=changed_lines(previous.get(name, ""), source),
        )
        for name, source in snapshot.items()
    ]


# --------------------------------------------------------------------------
# Diagrams
# --------------------------------------------------------------------------


class _Parser:
    """Caches parses: most files are unchanged between consecutive steps."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], TypeInfo] = {}

    def snapshot(self, snapshot: Snapshot) -> list[TypeInfo]:
        types = []
        for name, source in snapshot.items():
            key = (name, source)
            if key not in self._cache:
                self._cache[key] = parse_type(name, source)
            types.append(self._cache[key])
        return types


def _node_role(info: TypeInfo) -> StepRole:
    """A box's colour says what the type is, matching the legend: contracts are
    Declare, concrete classes Implement, the class with ``main`` Client.

    Colouring by the introducing step instead would paint every class from a
    pattern's opening "the problem" step as a pitfall forever.
    """
    if info.has_main:
        return StepRole.CLIENT
    if info.kind in (NodeKind.INTERFACE, NodeKind.ABSTRACT):
        return StepRole.DECLARATION
    return StepRole.IMPLEMENTATION


def _graph(
    types: list[TypeInfo],
    cells: Mapping[str, Cell],
    lanes: Any,
    previous: Optional[Graph],
) -> Graph:
    before_nodes = {node.id: node for node in previous.nodes} if previous else {}
    before_edges = (
        {(e.source, e.target, e.kind, e.label) for e in previous.edges} if previous else set()
    )

    nodes = []
    for info in types:
        old = before_nodes.get(info.name)
        old_members = {member.text for member in old.members} if old else set()
        nodes.append(
            GraphNode(
                id=info.name,
                label=info.name,
                kind=info.kind,
                col=cells[info.name][0],
                row=cells[info.name][1],
                role=_node_role(info),
                is_new=old is None,
                members=[
                    Member(
                        text=member.text,
                        is_static=member.is_static,
                        is_abstract=member.is_abstract,
                        is_new=old is not None and member.text not in old_members,
                    )
                    for member in info.members
                ],
            )
        )
    edges = [
        GraphEdge(
            source=relation.source,
            target=relation.target,
            kind=relation.kind,
            label=relation.label,
            is_new=(relation.source, relation.target, relation.kind, relation.label)
            not in before_edges,
        )
        for relation in relations(types)
    ]
    return Graph(nodes=nodes, edges=edges, lanes=lanes)


# --------------------------------------------------------------------------
# Trace
# --------------------------------------------------------------------------


def _locate(snapshot: Snapshot, file: str, snippet: str) -> CodeRef:
    if file not in snapshot:
        raise AuthoringError(f"trace refers to {file}, which does not exist at that step")
    hits = [
        number
        for number, line in enumerate(snapshot[file].splitlines(), start=1)
        if snippet in line
    ]
    if len(hits) != 1:
        raise AuthoringError(
            f"trace snippet {snippet!r} matches {len(hits)} lines of {file}; it must match one"
        )
    return CodeRef(file=file, line=hits[0])


def _trace(spec: TraceSpec, steps: list[Step], snapshots: list[Snapshot]) -> Trace:
    messages = []
    for position, message in enumerate(spec.messages):
        revealing = next(
            (i for i, step in enumerate(steps) if step.trace_upto > position), None
        )
        if revealing is None:
            raise AuthoringError(f"trace message {position} is never revealed")
        code_ref = _locate(snapshots[revealing], *message.at) if message.at else None
        messages.append(
            Message(
                source=message.source,
                target=message.target,
                label=message.label,
                kind=message.kind,
                note=message.note,
                code_ref=code_ref,
            )
        )
    return Trace(actors=list(spec.actors), messages=messages, fragments=list(spec.fragments))


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------


def build_pattern(
    *,
    steps: Sequence[StepSpec],
    lanes: Sequence[Lane] = (),
    trace: Optional[TraceSpec] = None,
    layout: Optional[Mapping[str, Cell]] = None,
    type_lanes: Optional[Mapping[str, str]] = None,
    **fields: Any,
) -> Pattern:
    """Turn authored step specs into a validated Pattern.

    A type's diagram lane defaults to the lane of the step that introduced it;
    ``type_lanes`` pins it explicitly, for steps that add types to several lanes.
    """
    lane_index = {lane.id: position for position, lane in enumerate(lanes)}
    for name, lane in (type_lanes or {}).items():
        if lane not in lane_index:
            raise AuthoringError(f"type_lanes puts {name} in unknown lane {lane!r}")
    parser = _Parser()

    # Pass 1: snapshots, which step introduced each type, and in which lane.
    main: list[Snapshot] = []
    options: list[list[Snapshot]] = []
    first_role: dict[str, StepRole] = {}
    lane_of: dict[str, int] = {}
    union: dict[str, TypeInfo] = {}

    snapshot: Snapshot = {}
    for spec in steps:
        if spec.options:
            if spec.files or spec.remove:
                raise AuthoringError(
                    f"step {spec.title!r}: a fork changes code only through its options"
                )
            branch = [_apply(snapshot, o.files, o.remove) for o in spec.options]
            chosen = [i for i, o in enumerate(spec.options) if o.recommended]
            if len(chosen) != 1:
                raise AuthoringError(f"step {spec.title!r}: recommend exactly one option")
            candidates = [*branch, branch[chosen[0]]]
            next_snapshot = branch[chosen[0]]
        else:
            branch = []
            next_snapshot = _apply(snapshot, spec.files, spec.remove)
            candidates = [next_snapshot]

        for candidate in candidates:
            for info in parser.snapshot(candidate):
                union[info.name] = info  # latest kind wins: a class may turn abstract
                if info.name not in first_role:
                    first_role[info.name] = spec.role
                    lane = (type_lanes or {}).get(info.name, spec.lane)
                    lane_of[info.name] = lane_index.get(lane, 0) if lane else 0

        main.append(next_snapshot)
        options.append(branch)
        snapshot = next_snapshot

    order = list(first_role)  # first-appearance order
    cells, bands = place(
        [union[name] for name in order],
        lane_of,
        [lane.title for lane in lanes],
        layout,
    )

    # Pass 2: steps, with files diffed and diagrams derived.
    built: list[Step] = []
    previous_snapshot: Snapshot = {}
    previous_graph: Optional[Graph] = None
    shown = 0  # trace messages visible so far; later steps keep them visible
    for position, spec in enumerate(steps):
        shown = max(shown, spec.trace_upto)
        graph = _graph(parser.snapshot(main[position]), cells, bands, previous_graph)
        built_options = [
            Option(
                key=option.key,
                title=option.title,
                explanation=option.explanation,
                recommended=option.recommended,
                files=_java_files(previous_snapshot, options[position][i]),
                structure=_graph(
                    parser.snapshot(options[position][i]),
                    cells,
                    bands,
                    previous_graph,
                ),
            )
            for i, option in enumerate(spec.options)
        ]
        built.append(
            Step(
                index=position + 1,
                title=spec.title,
                role=spec.role,
                explanation=spec.explanation,
                lane=spec.lane,
                files=_java_files(previous_snapshot, main[position]),
                structure=graph,
                options=built_options,
                reveal=spec.reveal,
                trace_upto=shown,
                teaches=list(spec.teaches),
            )
        )
        previous_snapshot = main[position]
        previous_graph = graph

    return Pattern(
        steps=built,
        lanes=list(lanes),
        trace=_trace(trace, built, main) if trace else None,
        **fields,
    )
