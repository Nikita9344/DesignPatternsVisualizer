// Generic sequence-diagram renderer: lifelines, messages, and UML combined
// fragments (loop / alt / opt). Every pattern's runtime story uses it.
//
// Only the first `upto` messages are drawn; those from `from` onwards are the
// ones this step revealed, and are drawn in the step's colour.

import { MONO_CHAR, svg } from './text.js';

const HEAD_H = 28;
const HEAD_PAD = 14;
const TOP = 14;
const FIRST_ROW = 30;
const ROW = 44;
const MIN_COL = 135;
const MARGIN = 20;
const SELF_W = 34;
const FRAGMENT_HEAD = 26;
const FRAGMENT_FOOT = 14;
const NOTE_ROOM = 14;

let uid = 0;

function arrowMarkers(defs, id, role) {
  const make = (name, path, filled, colour) => {
    const marker = svg('marker', {
      id: `${id}-${name}`, viewBox: '0 0 12 12', refX: 11, refY: 6,
      markerWidth: 11, markerHeight: 11, orient: 'auto-start-reverse',
      markerUnits: 'userSpaceOnUse',
    });
    marker.append(svg('path', {
      d: path,
      style: `fill: ${filled ? colour : 'none'}; stroke: ${colour}; stroke-width: 1.5`,
    }));
    defs.append(marker);
  };
  const plain = 'var(--ink-context)';
  const fresh = `var(--role-${role}-ink)`;
  make('call', 'M1,1 L11,6 L1,11 Z', true, plain);
  make('open', 'M1,1 L11,6 L1,11', false, plain);
  make('call-new', 'M1,1 L11,6 L1,11 Z', true, fresh);
  make('open-new', 'M1,1 L11,6 L1,11', false, fresh);
}

/**
 * Draw `trace` into `container`.
 * @param {object} trace    {actors, messages, fragments}
 * @param {object} options  {upto, from, role}
 * @returns {string[]} a plain-text description, one line per visible message
 */
export function renderSequence(container, trace, { upto, from, role }) {
  container.replaceChildren();
  const id = `s${(uid += 1)}`;
  const visible = trace.messages.slice(0, upto);

  // A self call's label and note sit to the right of its loop. They may cross
  // a neighbouring lifeline, but the canvas and any fragment must hold them.
  const selfReach = (m) => SELF_W + 6
    + Math.max(m.label.length, (m.note || '').length) * MONO_CHAR + 10;
  const widths = trace.actors.map((actor) => {
    const own = actor.label.length * MONO_CHAR + HEAD_PAD * 2;
    const labels = visible
      .filter((m) => m.source === actor.id || m.target === actor.id)
      .map((m) => (m.label.length + 2) * MONO_CHAR);
    return Math.max(MIN_COL, own + 24, ...labels.map((w) => w * 0.75));
  });
  const centres = [];
  let x = MARGIN;
  widths.forEach((width) => {
    centres.push(x + width / 2);
    x += width;
  });
  const selfEdge = visible.filter((m) => m.kind === 'self')
    .map((m) => centres[trace.actors.findIndex((a) => a.id === m.source)] + selfReach(m));
  const totalWidth = Math.max(x + MARGIN + SELF_W, ...selfEdge.map((e) => e + MARGIN));
  // A fragment's label tab needs room above its first message, and its box
  // needs room below its last one, so rows shift down past every fragment edge.
  const opened = (index) => trace.fragments.filter((f) => f.first <= index && f.first < upto).length;
  const closed = (index) => trace.fragments.filter((f) => f.last < index && f.first < upto).length;
  // A note hangs below its message, so a fragment opening right after a noted
  // message starts a little lower, clear of the note.
  const noteBefore = (index) => trace.fragments.filter((f) => f.first < upto && f.first <= index
    && f.first > 0 && trace.messages[f.first - 1].note).length;
  const rowY = (index) =>
    TOP + HEAD_H + FIRST_ROW + index * ROW + opened(index) * FRAGMENT_HEAD
    + closed(index) * FRAGMENT_FOOT + noteBefore(index) * NOTE_ROOM;
  const totalHeight = rowY(Math.max(visible.length, 1)) + 10;
  const xOf = new Map(trace.actors.map((actor, i) => [actor.id, centres[i]]));

  const root = svg('svg', {
    class: 'diagram sequence',
    width: Math.ceil(totalWidth),
    height: Math.ceil(totalHeight),
    viewBox: `0 0 ${Math.ceil(totalWidth)} ${Math.ceil(totalHeight)}`,
    'aria-hidden': 'true',
  });
  const defs = svg('defs');
  arrowMarkers(defs, id, role);
  root.append(defs);

  // Fragments first, so messages draw over their boxes.
  trace.fragments.forEach((fragment) => {
    if (fragment.first >= upto) return;
    const last = Math.min(fragment.last, upto - 1);
    const inside = trace.messages.slice(fragment.first, last + 1);
    const xs = inside.flatMap((m) => [xOf.get(m.source), xOf.get(m.target)]);
    // Nested fragments are inset by their depth, so an inner box never shares a
    // border with the one around it.
    const depth = trace.fragments.filter((other) => other !== fragment
      && other.first <= fragment.first && other.last >= fragment.last).length;
    const left = Math.min(...xs) - 60 + depth * 14;
    const reach = inside.filter((m) => m.kind === 'self')
      .map((m) => xOf.get(m.source) + selfReach(m));
    const right = Math.max(Math.max(...xs) + 60 + SELF_W, ...reach) - depth * 14;
    const top = rowY(fragment.first) - 30 - FRAGMENT_HEAD + 4;
    const bottom = rowY(last) + 24 - depth * 6;
    const label = `${fragment.kind} [${fragment.label}]`;
    const isNew = fragment.first >= from || last >= from;
    const g = svg('g', { class: `fragment${isNew ? ' is-new' : ''}` });
    g.append(
      svg('rect', {
        class: 'fragment-box', x: left, y: top, width: right - left, height: bottom - top, rx: 4,
        style: isNew ? `stroke: var(--role-${role}-ink)` : undefined,
      }),
      svg('path', {
        class: 'fragment-tab',
        d: `M${left},${top + 18} H${left + label.length * 6.6 + 14} L${left + label.length * 6.6 + 22},${top + 10} V${top} H${left} Z`,
        style: isNew ? `fill: var(--role-${role}-fill); stroke: var(--role-${role}-ink)` : undefined,
      }),
      svg('text', { class: 'fragment-label', x: left + 6, y: top + 13 }, label),
    );
    root.append(g);
  });

  // Lifelines and heads.
  trace.actors.forEach((actor, i) => {
    const cx = centres[i];
    const headW = Math.min(widths[i] - 16, actor.label.length * MONO_CHAR + HEAD_PAD * 2);
    root.append(
      svg('line', { class: 'lifeline', x1: cx, y1: TOP + HEAD_H, x2: cx, y2: totalHeight - 4 }),
      svg('rect', {
        class: 'actor-box', x: cx - headW / 2, y: TOP, width: headW, height: HEAD_H, rx: 6,
      }),
      svg('text', {
        class: 'actor-label', x: cx, y: TOP + HEAD_H / 2 + 4, 'text-anchor': 'middle',
      }, actor.label),
    );
  });

  const name = new Map(trace.actors.map((actor) => [actor.id, actor.label]));
  const description = [];

  visible.forEach((message, index) => {
    const isNew = index >= from;
    const y = rowY(index);
    const x1 = xOf.get(message.source);
    const x2 = xOf.get(message.target);
    const isReturn = message.kind === 'return';
    const head = isReturn ? 'open' : 'call';
    const g = svg('g', { class: `message kind-${message.kind}${isNew ? ' is-new' : ''}` });
    const style = isNew ? `stroke: var(--role-${role}-ink)` : undefined;
    const marker = `url(#${id}-${head}${isNew ? '-new' : ''})`;
    const label = message.kind === 'create' ? `«create» ${message.label}` : message.label;

    let labelX = (x1 + x2) / 2;
    let anchor = 'middle';
    if (message.source === message.target) {
      g.append(svg('path', {
        class: 'message-line',
        d: `M${x1},${y - 8} H${x1 + SELF_W} V${y + 8} H${x1 + 3}`,
        'marker-end': marker,
        style,
      }));
      labelX = x1 + SELF_W + 6;
      anchor = 'start';
    } else {
      g.append(svg('line', {
        class: `message-line${isReturn ? ' is-return' : ''}`,
        x1, y1: y, x2: x2 + (x2 > x1 ? -2 : 2), y2: y,
        'marker-end': marker,
        style,
      }));
    }
    g.append(svg('text', {
      class: 'message-label', x: labelX, y: y - 8, 'text-anchor': anchor,
    }, label));
    if (message.note) {
      g.append(svg('text', {
        class: 'message-note', x: labelX, y: y + 16, 'text-anchor': anchor,
      }, message.note));
    }
    root.append(g);

    description.push(
      `${index + 1}. ${name.get(message.source)} to ${name.get(message.target)}: ${label}`
      + `${message.note ? ` (${message.note})` : ''}${isNew ? ' (new)' : ''}`,
    );
  });

  container.append(root);
  return description;
}
