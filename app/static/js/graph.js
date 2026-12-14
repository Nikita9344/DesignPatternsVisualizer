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

/** Where the segment from a's centre toward b's centre leaves rectangle a. */
function exitPoint(a, b) {
  const ax = a.x + a.width / 2;
  const ay = a.y + a.height / 2;
  const dx = b.x + b.width / 2 - ax;
  const dy = b.y + b.height / 2 - ay;
  if (!dx && !dy) return { x: ax, y: ay };
  const scale = Math.min(
    dx ? a.width / 2 / Math.abs(dx) : Infinity,
    dy ? a.height / 2 / Math.abs(dy) : Infinity,
  );
  return { x: ax + dx * scale, y: ay + dy * scale };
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
  const left = MARGIN + (usesLeftGutter ? 64 : 0);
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
    left + MARGIN + colWidths.reduce((sum, w) => sum + w, 0)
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

  // Edges under nodes. Parallel edges between one pair fan out.
  const pairCount = new Map();
  const pairSeen = new Map();
  // Edges that skip a row inside one column run along a side gutter, so they
  // never cut through the sibling between (a ladder's third product -> its
  // interface). Each one gets its own offset so parallel paths stay apart.
  const gutterUse = new Map();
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
    const group = svg('g', { class: cls });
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
      const start = exitPoint(a, b);
      const end = exitPoint(b, a);
      const length = Math.hypot(end.x - start.x, end.y - start.y) || 1;
      const nx = (-(end.y - start.y) / length) * spread;
      const ny = ((end.x - start.x) / length) * spread;
      group.append(svg('line', {
        x1: start.x + nx, y1: start.y + ny, x2: end.x + nx, y2: end.y + ny,
        'marker-end': marker,
        style,
      }));
      labelAt = { x: (start.x + end.x) / 2 + nx, y: (start.y + end.y) / 2 + ny - 5, anchor: 'middle' };
    }
    if (label) {
      group.append(svg('text', {
        class: 'edge-label', x: labelAt.x, y: labelAt.y, 'text-anchor': labelAt.anchor,
      }, label));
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

  container.append(root);
  return [...nodeText, ...edgeText];
}

