"""Place diagram nodes on an integer grid.

Columns come from lanes, so a pattern's parallel hierarchies sit side by side;
rows come from what kind of type a node is, so contracts sit above the classes
that implement them and the client sits at the bottom.

With two or more lanes the diagram is a "ladder": each lane is one column and
siblings stack downwards, so parallel hierarchies line up row by row (a
concrete creator sits directly across from the product it creates). With one
lane, siblings spread sideways instead.

Positions are computed once from every type the pattern ever shows, so a node
keeps its place as the diagram grows step by step. The client collapses
columns and rows that are empty at a given step.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Optional

from app.engine.java_structure import TypeInfo
from app.schemas import LaneBand, NodeKind

BAND = {
    NodeKind.INTERFACE: 0,
    NodeKind.ABSTRACT: 1,
    NodeKind.CLASS: 2,
    NodeKind.ENUM: 2,
}
CLIENT_BAND = 3

Cell = tuple[int, int]


def band(info: TypeInfo, stacked: bool = False) -> int:
    """Row band: contracts on top, implementations below, the client at the bottom.

    Stacked (ladder) layouts merge interfaces and abstract classes into one
    contracts band, so the two hierarchies' tops line up on the same row.
    """
    if info.has_main:
        return CLIENT_BAND
    if stacked:
        return 0 if info.kind in (NodeKind.INTERFACE, NodeKind.ABSTRACT) else 2
    return BAND[info.kind]


def place(
    types: Sequence[TypeInfo],
    lane_of: Mapping[str, int],
    lane_titles: Sequence[str],
    overrides: Optional[Mapping[str, Cell]] = None,
) -> tuple[dict[str, Cell], list[LaneBand]]:
    """Grid cell for every type, plus each lane's column span.

    ``types`` must be in first-appearance order; that order decides who sits
    before whom inside a lane.
    """
    stacked = len(lane_titles) >= 2
    lane_count = max([len(lane_titles), 1, *(lane + 1 for lane in lane_of.values())])
    groups: dict[tuple[int, int], list[str]] = {}
    for info in types:
        key = (lane_of.get(info.name, 0), band(info, stacked))
        groups.setdefault(key, []).append(info.name)

    cells: dict[str, Cell] = {}
    if stacked:
        # One column per lane; each band is as tall as its fullest lane.
        bands_used = sorted({b for _, b in groups})
        heights = {
            b: max(len(n) for (_, gb), n in groups.items() if gb == b) for b in bands_used
        }
        row_offset, offset = {}, 0
        for b in bands_used:
            row_offset[b] = offset
            offset += heights[b]
        for (lane, b), names in groups.items():
            for position, name in enumerate(names):
                cells[name] = (lane, row_offset[b] + position)
        widths = [1 if any(lane == i for lane, _ in groups) else 0 for i in range(lane_count)]
        offsets = list(range(lane_count))
    else:
        widths = [
            max([len(names) for (lane, _), names in groups.items() if lane == index] or [0])
            for index in range(lane_count)
        ]
        offsets = [sum(widths[:index]) for index in range(lane_count)]
        for (lane, row), names in groups.items():
            for position, name in enumerate(names):
                cells[name] = (offsets[lane] + position, row)

    for name, cell in (overrides or {}).items():
        if name in cells:
            cells[name] = cell

    bands = [
        LaneBand(title=lane_titles[index], first_col=offsets[index], span=widths[index])
        for index in range(len(lane_titles))
        if widths[index]
    ]
    return cells, bands
