// Generic diagram renderer: nodes on an integer grid plus typed edges, drawn
// as SVG. Used for every pattern's class diagram and for State's state machine.
//
// The server decides which grid cell each node lives in; this module only
// turns cells into pixels. Columns and rows that are empty at the current step
// collapse, so an early step's diagram is compact and grows as types appear.

import { MONO_CHAR, svg } from './text.js';

const LINE = 15;
const PAD_X = 10;
const PAD_Y = 7;
const GAP_X = 60;
const GAP_Y = 48;
const LANE_HEAD = 28;
const MARGIN = 16;
const MIN_WIDTH = 110;

const STEREOTYPE = { interface: '«interface»', abstract: '«abstract»', enum: '«enum»' };
const EDGE_WORD = {
  implements: 'implements',
  extends: 'extends',
  has: 'has',
  has_many: 'has many',
  creates: 'creates',
  uses: 'uses',
  transition: 'on',
};

let uid = 0;

function nodeLines(node) {
  const header = [];
  if (STEREOTYPE[node.kind]) header.push({ text: STEREOTYPE[node.kind], cls: 'stereotype' });
  header.push({ text: node.label, cls: 'name' });
  return { header, members: node.members };
}

function measure(node) {
  const { header, members } = nodeLines(node);
  const longest = Math.max(...header.map((l) => l.text.length), ...members.map((m) => m.text.length));
  const width = Math.max(MIN_WIDTH, longest * MONO_CHAR + PAD_X * 2);
  const height =
    PAD_Y * 2 + header.length * LINE + (members.length ? members.length * LINE + 8 : 0);
  return { width, height };
}

/** Map sparse grid indices to consecutive ones, keeping order. */
function compact(values) {
  const used = [...new Set(values)].sort((a, b) => a - b);
  return new Map(used.map((value, index) => [value, index]));
}

function markers(defs, id, role) {
  const make = (name, path, filled, colour) => {
    const marker = svg('marker', {
      id: `${id}-${name}`,
      viewBox: '0 0 12 12',
      refX: 11,
      refY: 6,
      markerWidth: 12,
      markerHeight: 12,
      orient: 'auto-start-reverse',
      markerUnits: 'userSpaceOnUse',
    });
    marker.append(
      svg('path', {
        d: path,
        style: `fill: ${filled ? colour : 'var(--surface)'}; stroke: ${colour}; stroke-width: 1.4`,
      }),
    );
    defs.append(marker);
  };
  const plain = 'var(--ink-context)';
  const fresh = `var(--role-${role}-ink)`;
  make('tri', 'M1,1 L11,6 L1,11 Z', false, plain);
  make('arrow', 'M1,1 L11,6 L1,11', false, plain);
  make('tri-new', 'M1,1 L11,6 L1,11 Z', false, fresh);
  make('arrow-new', 'M1,1 L11,6 L1,11', false, fresh);
}

/**
 * Draw `graph` into `container`.
 * @param {object} graph   {nodes, edges, lanes}
 * @param {object} options {role}: the current step's role, used for what is new
 * @returns {string[]} a plain-text description, one line per node and edge
 */
export function renderGraph(container, graph, { role }) {
  container.replaceChildren();
  const id = `g${(uid += 1)}`;
  if (!graph.nodes.length) return [];

  const colIndex = compact(graph.nodes.map((n) => n.col));
  const rowIndex = compact(graph.nodes.map((n) => n.row));
  const sizes = new Map(graph.nodes.map((node) => [node.id, measure(node)]));

  const colWidths = Array(colIndex.size).fill(0);
  const rowHeights = Array(rowIndex.size).fill(0);
  graph.nodes.forEach((node) => {
    const { width, height } = sizes.get(node.id);
    const c = colIndex.get(node.col);
    const r = rowIndex.get(node.row);
    colWidths[c] = Math.max(colWidths[c], width);
    rowHeights[r] = Math.max(rowHeights[r], height);
  });

  const top = MARGIN + (graph.lanes.length ? LANE_HEAD : 0);
  // Edges routed along the first column's left gutter put their label to the
  // left of it, so the diagram needs a wider left margin when there are any.
  const usesLeftGutter = graph.edges.some((edge) => {
    const a = graph.nodes.find((n) => n.id === edge.source);
    const b = graph.nodes.find((n) => n.id === edge.target);
    return a !== b && colIndex.get(a.col) === 0 && colIndex.get(b.col) === 0
      && Math.abs(rowIndex.get(a.row) - rowIndex.get(b.row)) > 1;
  });
  // Room for a gutter line plus its label (the longest, «creates», is ~60px).
  const GUTTER_ROOM = 96;
  const left = MARGIN + (usesLeftGutter ? GUTTER_ROOM : 0);
  const lastCol = colWidths.length - 1;
  const usesRightGutter = graph.edges.some((edge) => {
    const a = graph.nodes.find((n) => n.id === edge.source);
    const b = graph.nodes.find((n) => n.id === edge.target);
    return a !== b && lastCol > 0 && colIndex.get(a.col) === lastCol
      && colIndex.get(b.col) === lastCol
      && Math.abs(rowIndex.get(a.row) - rowIndex.get(b.row)) > 1;
  });
  // Self-loops stick out to the right of their node; reserve room for them,
  // but only in the columns that actually have one.
  const loopCols = new Set(
    graph.edges
      .filter((e) => e.source === e.target)
      .map((e) => colIndex.get(graph.nodes.find((n) => n.id === e.source).col)),
  );
  const loopRoom = (c) => (loopCols.has(c) ? 90 : 0);
  const colX = colWidths.map((_, c) =>
    left + colWidths.slice(0, c).reduce((sum, w, i) => sum + w + GAP_X + loopRoom(i), 0));
  const rowY = rowHeights.map((_, r) =>
    top + rowHeights.slice(0, r).reduce((sum, h) => sum + h + GAP_Y, 0));

  const boxes = new Map();
  graph.nodes.forEach((node) => {
    const { width, height } = sizes.get(node.id);
    const c = colIndex.get(node.col);
    const r = rowIndex.get(node.row);
    boxes.set(node.id, { x: colX[c] + (colWidths[c] - width) / 2, y: rowY[r], width, height, c, r });
  });

  const totalWidth =
    left + MARGIN + (usesRightGutter ? GUTTER_ROOM : 0) + colWidths.reduce((sum, w) => sum + w, 0)
    + (colWidths.length - 1) * GAP_X + colWidths.reduce((sum, _, c) => sum + loopRoom(c), 0);
  const totalHeight =
    top + MARGIN + rowHeights.reduce((sum, h) => sum + h, 0) + (rowHeights.length - 1) * GAP_Y;

  const root = svg('svg', {
    class: 'diagram',
    width: Math.ceil(totalWidth),
    height: Math.ceil(totalHeight),
    viewBox: `0 0 ${Math.ceil(totalWidth)} ${Math.ceil(totalHeight)}`,
    'aria-hidden': 'true',
  });
  const defs = svg('defs');
  markers(defs, id, role);
  root.append(defs);

  // Lane bands behind everything, so parallel hierarchies read as columns.
  graph.lanes.forEach((lane) => {
    const cols = [...colIndex.entries()]
      .filter(([col]) => col >= lane.first_col && col < lane.first_col + lane.span)
      .map(([, c]) => c);
    if (!cols.length) return;
    const left = colX[Math.min(...cols)] - GAP_X / 2 + 8;
    const right = colX[Math.max(...cols)] + colWidths[Math.max(...cols)]
      + loopRoom(Math.max(...cols)) + GAP_X / 2 - 8;
    root.append(
      svg('rect', {
        class: 'lane-band',
        x: left,
        y: MARGIN - 6,
        width: right - left,
        height: totalHeight - MARGIN,
        rx: 10,
      }),
      svg('text', { class: 'lane-title', x: left + 12, y: MARGIN + 12 }, lane.title),
    );
  });

  const edgeText = [];
  const nodeText = [];
  const labels = [];

  // Edges under nodes. Parallel edges between one pair fan out.
  const pairCount = new Map();
  const pairSeen = new Map();
  // Edges that skip a row inside one column run along a side gutter, so they
  // never cut through the sibling between (a ladder's third product -> its
  // interface). Each one gets its own offset so parallel paths stay apart.
  const gutterUse = new Map();

  // Channel routing. Nodes sit on a grid, so the gaps between rows and between
  // columns are free space ("channels"). Every edge that cannot be a short
  // straight connector travels only along channels and enters a box through
  // its side, so no edge ever passes through a box. Edges sharing a channel,
  // or a side of a box, fan out onto separate tracks.
  const occupied = new Set([...boxes.values()].map((b) => `${b.c},${b.r}`));
  const lastRow = rowHeights.length - 1;
  const rowGap = (r, below) =>
    (below ? rowY[r] + rowHeights[r] + GAP_Y / 2 : rowY[r] - GAP_Y / 2);
  const colGap = (c, right) =>
    (right ? colX[c] + colWidths[c] + loopRoom(c) + GAP_X / 2 : colX[c] - GAP_X / 2);
  const tracks = new Map();
  const fan = (key, step) => {
    const k = tracks.get(key) || 0;
    tracks.set(key, k + 1);
    return k === 0 ? 0 : (k % 2 ? -1 : 1) * Math.ceil(k / 2) * step;
  };
  // Labels on a shared row channel are placed after every edge is routed, so
  // they can be spaced evenly by how many share it.
  const channelLabels = new Map();
  const blockedRow = (a, b) => {
    for (let c = Math.min(a.c, b.c) + 1; c < Math.max(a.c, b.c); c += 1) {
      if (occupied.has(`${c},${a.r}`)) return true;
    }
    return false;
  };
  // A straight connector between neighbours, perfectly horizontal or vertical:
  // it runs through the middle of the span both boxes share.
  const straight = (a, b, spread) => {
    if (a.r === b.r) {
      const y = (Math.max(a.y, b.y) + Math.min(a.y + a.height, b.y + b.height)) / 2 + spread;
      return a.x < b.x ? [a.x + a.width, y, b.x, y] : [a.x, y, b.x + b.width, y];
    }
    const x = (Math.max(a.x, b.x) + Math.min(a.x + a.width, b.x + b.width)) / 2 + spread;
    return a.y < b.y ? [x, a.y + a.height, x, b.y] : [x, a.y, x, b.y + b.height];
  };
  graph.edges.forEach((edge) => {
    const key = [edge.source, edge.target].sort().join('|');
    pairCount.set(key, (pairCount.get(key) || 0) + 1);
  });

  graph.edges.forEach((edge) => {
    const key = [edge.source, edge.target].sort().join('|');
    const nth = pairSeen.get(key) || 0;
    pairSeen.set(key, nth + 1);

    const cls = `edge kind-${edge.kind}${edge.is_new ? ' is-new' : ''}`;
    const head = ['implements', 'extends'].includes(edge.kind) ? 'tri' : 'arrow';
    const marker = `url(#${id}-${head}${edge.is_new ? '-new' : ''})`;
    const style = edge.is_new ? `stroke: var(--role-${role}-ink)` : undefined;
    const group = svg('g', { class: cls, 'data-source': edge.source, 'data-target': edge.target });
    const label = edge.kind === 'has' || edge.kind === 'has_many'
      ? `${edge.label}${edge.kind === 'has_many' ? ' [*]' : ''}`
      : ['creates', 'uses'].includes(edge.kind) ? `«${edge.kind}»` : edge.label;

    const a = boxes.get(edge.source);
    let labelAt;
    if (edge.source === edge.target) {
      const y0 = a.y + 14 + nth * 22;
      const x0 = a.x + a.width;
      group.append(svg('path', {
        d: `M${x0},${y0} C${x0 + 46},${y0 - 10} ${x0 + 46},${y0 + 26} ${x0},${y0 + 16}`,
        'marker-end': marker,
        style,
      }));
      labelAt = { x: x0 + 44, y: y0 + 9, anchor: 'start' };
    } else if (boxes.get(edge.target).c === a.c && Math.abs(boxes.get(edge.target).r - a.r) > 1) {
      const b = boxes.get(edge.target);
      const left = a.c === 0;
      const key = `${a.c}:${left ? 'L' : 'R'}`;
      const k = gutterUse.get(key) || 0;
      gutterUse.set(key, k + 1);
      const sx = left ? a.x : a.x + a.width;
      const tx = left ? b.x : b.x + b.width;
      // Clear the whole column, not just the two ends: a wider sibling between
      // them would otherwise sit on top of the gutter line.
      const outer = left ? colX[a.c] : colX[a.c] + colWidths[a.c];
      const gx = outer + (left ? -1 : 1) * (16 + k * 9);
      const sy = a.y + a.height / 2;
      const ty = b.y + b.height / 2 + (b.y > a.y ? -6 : 6);
      group.append(svg('path', {
        d: `M${sx},${sy} H${gx} V${ty} H${tx}`,
        'marker-end': marker,
        style,
      }));
      labelAt = { x: gx + (left ? -4 : 4), y: (sy + ty) / 2, anchor: left ? 'end' : 'start' };
    } else {
      const b = boxes.get(edge.target);
      const spread = (nth - (pairCount.get(key) - 1) / 2) * 16;
      const neighbours = (a.c === b.c && Math.abs(a.r - b.r) === 1)
        || (a.r === b.r && !blockedRow(a, b));
      if (neighbours) {
        const [x1, y1, x2, y2] = straight(a, b, spread);
        group.append(svg('line', { x1, y1, x2, y2, 'marker-end': marker, style }));
        labelAt = { x: (x1 + x2) / 2, y: (y1 + y2) / 2 - 5, anchor: 'middle' };
      } else if (a.r === b.r) {
        // Same row with a box in between: drop into the gap below (or above,
        // on the last row), run along it, and come back up into the target.
        const below = a.r < lastRow;
        const side = below ? 'B' : 'T';
        const hy = rowGap(a.r, below) + fan(`h${a.r}${below}`, 7);
        const sx = a.x + a.width / 2 + fan(`p${edge.source}${side}`, 12);
        const tx = b.x + b.width / 2 + fan(`p${edge.target}${side}`, 12);
        const sy = below ? a.y + a.height : a.y;
        const ty = below ? b.y + b.height : b.y;
        group.append(svg('path', {
          d: `M${sx},${sy} V${hy} H${tx} V${ty}`, 'marker-end': marker, style,
        }));
        labelAt = { channel: `h${a.r}${below}`, x1: sx, x2: tx, y: hy - 4 };
      } else {
        // Different rows: leave through the top or bottom into the row gap,
        // run along it to the column gap beside the target, then along that
        // to the target's side.
        const below = b.r > a.r;
        const right = a.c > b.c;
        const sx = a.x + a.width / 2 + fan(`p${edge.source}${below ? 'B' : 'T'}`, 12);
        const sy = below ? a.y + a.height : a.y;
        const hy = rowGap(a.r, below) + fan(`h${a.r}${below}`, 7);
        const vx = colGap(b.c, right) + fan(`v${b.c}${right}`, 7);
        const ty = b.y + b.height / 2 + fan(`p${edge.target}${right ? 'R' : 'L'}`, 9);
        const tx = right ? b.x + b.width : b.x;
        group.append(svg('path', {
          d: `M${sx},${sy} V${hy} H${vx} V${ty} H${tx}`, 'marker-end': marker, style,
        }));
        labelAt = Math.abs(vx - sx) > 60
          ? { channel: `h${a.r}${below}`, x1: sx, x2: vx, y: hy - 4 }
          : { x: vx + (right ? 4 : -4), y: (hy + ty) / 2, anchor: right ? 'start' : 'end' };
      }
    }
    if (label) {
      const text = svg('text', {
        class: `edge-label${edge.is_new ? ' is-new' : ''}`,
        x: labelAt.x,
        y: labelAt.y,
        'text-anchor': labelAt.anchor || 'middle',
      }, label);
      if (labelAt.channel) {
        if (!channelLabels.has(labelAt.channel)) channelLabels.set(labelAt.channel, []);
        channelLabels.get(labelAt.channel).push({ text, ...labelAt });
      }
      labels.push(text);
    }
    root.append(group);
    edgeText.push(`${edge.source} ${EDGE_WORD[edge.kind]} ${edge.target}${edge.label && edge.kind !== 'creates' ? ` (${edge.label})` : ''}`);
  });

  graph.nodes.forEach((node) => {
    const box = boxes.get(node.id);
    const { header, members } = nodeLines(node);
    const group = svg('g', { class: `node kind-${node.kind}${node.is_new ? ' is-new' : ''}` });

    group.append(svg('rect', {
      class: 'node-box',
      x: box.x, y: box.y, width: box.width, height: box.height, rx: 8,
      style: `fill: var(--role-${node.role}-fill); stroke: var(--role-${node.role}-line)`,
    }));
    if (node.is_new) {
      group.append(svg('rect', {
        class: 'node-new-ring',
        x: box.x - 4, y: box.y - 4, width: box.width + 8, height: box.height + 8, rx: 11,
        style: `stroke: var(--role-${role}-ink)`,
      }));
    }

    let y = box.y + PAD_Y + LINE - 4;
    header.forEach((line) => {
      group.append(svg('text', {
        class: `node-${line.cls}${['interface', 'abstract'].includes(node.kind) && line.cls === 'name' ? ' is-abstract' : ''}`,
        x: box.x + box.width / 2, y, 'text-anchor': 'middle',
      }, line.text));
      y += LINE;
    });

    if (members.length) {
      const dividerY = box.y + PAD_Y + header.length * LINE + 2;
      group.append(svg('line', {
        class: 'node-divider', x1: box.x, y1: dividerY, x2: box.x + box.width, y2: dividerY,
        style: `stroke: var(--role-${node.role}-line)`,
      }));
      y = dividerY + LINE - 2;
      members.forEach((member) => {
        if (member.is_new) {
          group.append(svg('rect', {
            class: 'member-new',
            x: box.x + 3, y: y - LINE + 4, width: box.width - 6, height: LINE,
            rx: 3,
            style: `fill: var(--role-${role}-line)`,
          }));
        }
        const classes = ['node-member'];
        if (member.is_static) classes.push('is-static');
        if (member.is_abstract) classes.push('is-abstract');
        if (member.is_new) classes.push('is-new');
        group.append(svg('text', { class: classes.join(' '), x: box.x + PAD_X, y }, member.text));
        y += LINE;
      });
    }
    root.append(group);

    const kind = node.kind === 'class' ? 'class' : node.kind;
    const memberText = members.length ? `: ${members.map((m) => m.text).join('; ')}` : '';
    nodeText.push(`${kind} ${node.label}${node.is_new ? ' (new)' : ''}${memberText}`);
  });

  channelLabels.forEach((group) => {
    group.forEach((entry, i) => {
      const x = entry.x1 + ((entry.x2 - entry.x1) * (i + 1)) / (group.length + 1);
      entry.text.setAttribute('x', String(x));
      entry.text.setAttribute('y', String(entry.y));
    });
  });

  // Last resort for any collisions that remain (parallel edges in one gutter,
  // labels from neighbouring channels): nudge a label down a line until it is
  // clear of every label already placed. Widths come from the monospace
  // metric, so this needs no DOM measurement.
  const placed = [];
  const rectOf = (text) => {
    const width = text.textContent.length * MONO_CHAR;
    const x = Number(text.getAttribute('x'));
    const y = Number(text.getAttribute('y'));
    const anchor = text.getAttribute('text-anchor');
    const left = anchor === 'start' ? x : anchor === 'end' ? x - width : x - width / 2;
    return { left, right: left + width, top: y - 10, bottom: y + 3 };
  };
  const clash = (r) => placed.some((q) =>
    r.left < q.right && q.left < r.right && r.top < q.bottom && q.top < r.bottom);
  labels.forEach((text) => {
    let rect = rectOf(text);
    for (let tries = 0; clash(rect) && tries < 6; tries += 1) {
      text.setAttribute('y', String(Number(text.getAttribute('y')) + 13));
      rect = rectOf(text);
    }
    placed.push(rect);
  });

  // Edge labels last, on their halo, so no line or box ever hides one.
  const labelLayer = svg('g', { class: 'edge-labels' });
  labels.forEach((label) => labelLayer.append(label));
  root.append(labelLayer);

  container.append(root);
  return [...nodeText, ...edgeText];
}

