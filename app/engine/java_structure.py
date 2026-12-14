"""Derive a class diagram from Java source.

The diagrams in the UI are not drawn by hand: they are computed from the same
code that javac compiles in the test suite, so a diagram can never claim a
relationship the code does not have.

This is deliberately not a general Java parser. It reads the constrained style
every pattern in this project is written in, and raises ``JavaParseError`` for
anything outside it, rather than guessing:

* one top-level type per file, declared at column 0;
* members of that type indented by exactly four spaces;
* anything nested deeper (method bodies, nested classes' members) is not a
  member of the top-level type, but is still scanned for ``new T(``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from app.schemas import EdgeKind, NodeKind


class JavaParseError(ValueError):
    """The source is outside the subset of Java this module understands."""


@dataclass
class MemberInfo:
    kind: str  # field | method | constructor | constant | nested
    text: str  # rendered UML-style, e.g. "- instance: AppConfig"
    type_ref: str = ""  # declared type of a field, used for relationships
    signature_types: list[str] = field(default_factory=list)  # return + parameter types
    name: str = ""
    is_static: bool = False
    is_abstract: bool = False


@dataclass
class TypeInfo:
    name: str
    kind: NodeKind
    file: str
    extends: list[str] = field(default_factory=list)
    implements: list[str] = field(default_factory=list)
    members: list[MemberInfo] = field(default_factory=list)
    created: list[str] = field(default_factory=list)  # type names after `new`
    has_main: bool = False


@dataclass
class Relation:
    source: str
    target: str
    kind: EdgeKind
    label: str = ""


# --------------------------------------------------------------------------
# Lexical clean-up
# --------------------------------------------------------------------------


def strip_comments_and_strings(source: str) -> str:
    """Blank out comments and literal contents, keeping line structure intact.

    Braces, semicolons and ``new`` inside a string or comment must not be read
    as code, so they are replaced with spaces; newlines are kept so that line
    numbers still line up with the original.
    """
    out: list[str] = []
    i, n = 0, len(source)
    while i < n:
        two = source[i : i + 2]
        char = source[i]
        if two == "//":
            while i < n and source[i] != "\n":
                out.append(" ")
                i += 1
        elif two == "/*":
            while i < n and source[i : i + 2] != "*/":
                out.append("\n" if source[i] == "\n" else " ")
                i += 1
            out.append("  ")
            i += 2
        elif char in "\"'":
            quote = char
            out.append(quote)
            i += 1
            while i < n and source[i] != quote:
                if source[i] == "\\":
                    out.append("  ")
                    i += 2
                    continue
                out.append("\n" if source[i] == "\n" else " ")
                i += 1
            out.append(quote)
            i += 1
        else:
            out.append(char)
            i += 1
    return "".join(out)


# --------------------------------------------------------------------------
# Declarations
# --------------------------------------------------------------------------

MODIFIERS = (
    "public|protected|private|abstract|final|static|sealed|non-sealed|"
    "synchronized|default|transient|volatile|native|strictfp"
)
TYPE_DECL = re.compile(
    rf"^(?P<mods>(?:(?:{MODIFIERS})\s+)*)"
    r"(?P<kind>class|interface|enum|record)\s+(?P<name>[A-Z]\w*)"
    r"(?P<generics>\s*<[^{]*?>)?(?P<header>[^{]*)\{"
)
# A top-level declaration starts at column 0; its header may wrap onto
# following lines (long extends/implements clauses) until the opening brace.
TYPE_START = re.compile(rf"^(?:(?:{MODIFIERS})\s+)*(?:class|interface|enum|record)\s+[A-Z]\w*")
METHOD = re.compile(
    rf"^(?P<mods>(?:(?:{MODIFIERS})\s+)*)(?:<[^>]+>\s+)?"
    r"(?:(?P<ret>[\w.<>\[\], ?]+?)\s+)?(?P<name>\w+)\s*\((?P<params>[^)]*)\)"
    r"(?:\s*throws\s+[\w., ]+)?\s*(?:\{|;)$"
)
FIELD = re.compile(
    rf"^(?P<mods>(?:(?:{MODIFIERS})\s+)*)(?P<type>[\w.<>\[\], ?]+?)\s+"
    r"(?P<name>\w+)\s*(?:=.*)?;$"
)
NESTED = re.compile(
    rf"^(?P<mods>(?:(?:{MODIFIERS})\s+)*)(?P<kind>class|interface|enum|record)\s+"
    r"(?P<name>\w+)"
)
ENUM_CONSTANTS = re.compile(
    r"^[A-Z][A-Z0-9_]*(?:\s*\([^)]*\))?(?:\s*,\s*[A-Z][A-Z0-9_]*(?:\s*\([^)]*\))?)*\s*[;,]?$"
)
NEW_TYPE = re.compile(r"\bnew\s+([A-Z]\w*)\s*[(<]")
COLLECTIONS = (
    "List|ArrayList|LinkedList|Set|HashSet|LinkedHashSet|TreeSet|Collection|"
    "Iterable|Queue|Deque|ArrayDeque|Stack|Map|HashMap|LinkedHashMap|TreeMap"
)
COLLECTION_TYPE = re.compile(rf"^(?:java\.util\.)?(?:{COLLECTIONS})\s*<")

VISIBILITY = {"public": "+", "protected": "#", "private": "-"}


def _split_types(clause: str) -> list[str]:
    """'Foo<Bar>, Baz' -> ['Foo', 'Baz'] (generic arguments dropped)."""
    depth, current, names = 0, [], []
    for char in clause:
        if char == "<":
            depth += 1
        elif char == ">":
            depth -= 1
        elif char == "," and depth == 0:
            names.append("".join(current))
            current = []
            continue
        if depth == 0 and char not in "<>":
            current.append(char)
    names.append("".join(current))
    return [name.strip().split(".")[-1] for name in names if name.strip()]


def _visibility(mods: str, in_interface: bool) -> str:
    for word in mods.split():
        if word in VISIBILITY:
            return VISIBILITY[word]
    return "+" if in_interface else "~"


def _params(raw: str) -> str:
    """'String a, int b' -> 'a: String, b: int'."""
    if not raw.strip():
        return ""
    rendered = []
    for part in _split_params(raw):
        bits = part.replace("final ", "").strip().rsplit(" ", 1)
        rendered.append(f"{bits[1]}: {bits[0]}" if len(bits) == 2 else part.strip())
    return ", ".join(rendered)


def _param_types(raw: str) -> list[str]:
    """'String a, List<Order> b' -> ['String', 'List<Order>']."""
    return [
        part.replace("final ", "").strip().rsplit(" ", 1)[0]
        for part in _split_params(raw)
        if part.strip()
    ]


def _split_params(raw: str) -> list[str]:
    depth, current, parts = 0, [], []
    for char in raw:
        if char == "<":
            depth += 1
        elif char == ">":
            depth -= 1
        if char == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    parts.append("".join(current))
    return [part for part in parts if part.strip()]


def _parse_member(text: str, owner: TypeInfo) -> Optional[MemberInfo]:
    """Turn one member declaration (joined onto a single line) into a MemberInfo."""
    text = re.sub(r"@\w+(\([^)]*\))?\s*", "", text).strip()
    in_interface = owner.kind is NodeKind.INTERFACE
    if not text or text in ("{", "static {"):
        return None

    nested = NESTED.match(text)
    if nested:
        vis = _visibility(nested.group("mods"), in_interface)
        return MemberInfo(
            kind="nested",
            text=f"{vis} {nested.group('kind')} {nested.group('name')}",
            name=nested.group("name"),
            is_static="static" in nested.group("mods").split(),
        )

    method = METHOD.match(text)
    if method and "=" not in text.split("(", 1)[0]:
        mods = method.group("mods").split()
        name = method.group("name")
        ret = (method.group("ret") or "").strip()
        vis = _visibility(method.group("mods"), in_interface)
        params = _params(method.group("params"))
        if not ret and name == owner.name:
            return MemberInfo(
                kind="constructor",
                text=f"{vis} {name}({params})",
                name=name,
                signature_types=_param_types(method.group("params")),
            )
        if not ret:
            raise JavaParseError(f"{owner.file}: cannot read member {text!r}")
        is_abstract = "abstract" in mods or (
            in_interface and "default" not in mods and "static" not in mods
        )
        if name == "main" and "static" in mods:
            owner.has_main = True
        suffix = "" if ret == "void" else f": {ret}"
        return MemberInfo(
            kind="method",
            text=f"{vis} {name}({params}){suffix}",
            name=name,
            is_static="static" in mods,
            is_abstract=is_abstract,
            signature_types=[ret, *_param_types(method.group("params"))],
        )

    if owner.kind is NodeKind.ENUM and ENUM_CONSTANTS.match(text):
        constants = re.findall(r"[A-Z][A-Z0-9_]*", text.split("(")[0] if "(" in text else text)
        return MemberInfo(kind="constant", text=", ".join(constants), is_static=True)

    found = FIELD.match(text)
    if found:
        mods = found.group("mods").split()
        vis = _visibility(found.group("mods"), in_interface)
        type_ref = found.group("type").strip()
        return MemberInfo(
            kind="field",
            text=f"{vis} {found.group('name')}: {type_ref}",
            type_ref=type_ref,
            name=found.group("name"),
            is_static="static" in mods or in_interface,
        )

    raise JavaParseError(f"{owner.file}: cannot read member {text!r}")


def parse_type(file_name: str, source: str) -> TypeInfo:
    """Parse the single top-level type declared in one file."""
    clean = strip_comments_and_strings(source)
    lines = clean.splitlines()

    starts = [i for i, line in enumerate(lines) if TYPE_START.match(line)]
    if len(starts) != 1:
        raise JavaParseError(
            f"{file_name}: expected exactly one top-level type, found {len(starts)}"
        )
    # Join a wrapped header up to its opening brace; the body starts after it.
    start = starts[0]
    while "{" not in lines[start] and start + 1 < len(lines):
        start += 1
    header = " ".join(line.strip() for line in lines[starts[0] : start + 1])
    decl = TYPE_DECL.match(header)
    if decl is None:
        raise JavaParseError(f"{file_name}: cannot read the type declaration {header!r}")

    name = decl.group("name")
    if f"{name}.java" != file_name:
        raise JavaParseError(f"{file_name} declares {name}; the file name must match")

    mods = decl.group("mods").split()
    kind = {
        "interface": NodeKind.INTERFACE,
        "enum": NodeKind.ENUM,
    }.get(decl.group("kind"), NodeKind.ABSTRACT if "abstract" in mods else NodeKind.CLASS)

    header = decl.group("header")
    info = TypeInfo(name=name, kind=kind, file=file_name)
    extends = re.search(r"\bextends\s+(.+?)(?=\bimplements\b|$)", header)
    implements = re.search(r"\bimplements\s+(.+)$", header)
    if extends:
        info.extends = _split_types(extends.group(1))
    if implements:
        info.implements = _split_types(implements.group(1))

    depth = 1
    buffer = ""
    for line in lines[start + 1 :]:
        stripped = line.strip()
        if depth == 1:
            if stripped == "}":
                break
            if stripped:
                starts_member = not buffer
                if starts_member and (not line.startswith("    ") or line.startswith("     ")):
                    raise JavaParseError(
                        f"{file_name}: members must be indented by exactly four spaces: "
                        f"{line!r}"
                    )
                buffer = f"{buffer} {stripped}".strip()
                if buffer.startswith("@") and not buffer.endswith((";", "{")):
                    buffer = ""  # an annotation alone on its line
                elif stripped.endswith((";", "{")) or stripped.endswith("};"):
                    member = _parse_member(buffer, info)
                    if member:
                        info.members.append(member)
                    buffer = ""
        depth += line.count("{") - line.count("}")
        if depth < 1:
            break

    if buffer:
        raise JavaParseError(f"{file_name}: unfinished declaration {buffer!r}")

    body = "\n".join(lines[start + 1 :])
    for created in NEW_TYPE.findall(body):
        if created not in info.created:
            info.created.append(created)
    return info


def parse_snapshot(files: dict[str, str]) -> list[TypeInfo]:
    """Parse every file of a snapshot, in file order."""
    return [parse_type(name, source) for name, source in files.items()]


# --------------------------------------------------------------------------
# Relationships
# --------------------------------------------------------------------------


def _field_relation(type_ref: str, known: set[str]) -> Optional[tuple[str, EdgeKind]]:
    """Which known type a field points at, and whether it holds one or many."""
    many = type_ref.endswith("[]") or bool(COLLECTION_TYPE.match(type_ref))
    names = re.findall(r"[A-Z]\w*", type_ref)
    targets = [name for name in names if name in known]
    if not targets:
        return None
    return targets[-1], (EdgeKind.HAS_MANY if many else EdgeKind.HAS)


def relations(types: list[TypeInfo]) -> list[Relation]:
    """Every relationship between the given types, deduplicated, in a stable order."""
    known = {info.name for info in types}
    found: list[Relation] = []
    seen: set[tuple[str, str, str, str]] = set()

    def add(relation: Relation) -> None:
        key = (relation.source, relation.target, relation.kind.value, relation.label)
        if key not in seen:
            seen.add(key)
            found.append(relation)

    for info in types:
        for parent in info.extends:
            if parent in known:
                add(Relation(info.name, parent, EdgeKind.EXTENDS))
        for parent in info.implements:
            if parent in known:
                add(Relation(info.name, parent, EdgeKind.IMPLEMENTS))
        for member in info.members:
            if member.kind != "field":
                continue
            target = _field_relation(member.type_ref, known)
            if target:
                add(Relation(info.name, target[0], target[1], member.name))
        for created in info.created:
            if created in known:
                add(Relation(info.name, created, EdgeKind.CREATES, "creates"))

    # "Uses": a type named in a method or constructor signature. Drawn only
    # when it adds information: not where a stronger link already joins the
    # two types, and not where an ancestor already shows the dependency (an
    # override returning the parent's type is inherited, not new).
    by_name = {info.name: info for info in types}
    linked = {(r.source, r.target) for r in found}
    mentioned = {
        info.name: {
            name
            for member in info.members
            for text in member.signature_types
            for name in re.findall(r"[A-Z]\w*", text)
            if name in known and name != info.name
        }
        for info in types
    }

    def ancestors(name: str, seen: frozenset = frozenset()) -> set[str]:
        info = by_name.get(name)
        if info is None or name in seen:
            return set()
        parents = {p for p in info.extends + info.implements if p in known}
        result = set(parents)
        for parent in parents:
            result |= ancestors(parent, seen | {name})
        return result

    for info in types:
        inherited = set()
        for parent in ancestors(info.name):
            inherited |= mentioned[parent] | {t for s, t in linked if s == parent}
        for target in sorted(mentioned[info.name]):
            if (info.name, target) in linked or target in inherited:
                continue
            add(Relation(info.name, target, EdgeKind.USES, "uses"))
    return found
