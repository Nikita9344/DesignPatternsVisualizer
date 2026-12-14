// The step flow: one box per revealed step, joined by connectors.
//
// With two or more lanes the boxes sit in swimlane columns, so a pattern's
// parallel hierarchies (e.g. Product and Creator) read side by side; with one
// lane it is a single column. A fork step shows its options as chips.

import { el, paintRole, svg } from './text.js';

/**
 * @param {HTMLElement} list
 * @param {object} options
 * @param {object} options.pattern
 * @param {number} options.revealed   how many steps are visible
 * @param {number} options.current    the step shown in the detail panel
 * @param {object} options.roles      role -> {label, meaning}
 * @param {?string} options.optionKey selected option of the current step
 * @param {?number} options.animateIndex
 * @param {Function} options.onSelect called with (stepIndex, optionKey?)
 */
export function renderTimeline(list, options) {
  const { pattern, revealed, current, roles, optionKey, animateIndex, onSelect } = options;
  const lanes = pattern.lanes.length >= 2 ? pattern.lanes : [];
  const laneIndex = new Map(lanes.map((lane, i) => [lane.id, i]));

  list.replaceChildren();
  list.classList.toggle('has-lanes', lanes.length > 0);
  list.style.setProperty('--lane-count', String(Math.max(lanes.length, 1)));

  lanes.forEach((lane, i) => {
    const head = el('li', 'lane-head', lane.title);
    head.setAttribute('aria-hidden', 'true');
    head.style.gridColumn = String(i + 1);
    head.style.gridRow = '1';
    list.append(head);
  });

  pattern.steps.slice(0, revealed).forEach((step) => {
    const item = el('li', 'flow-step');
    paintRole(item, step.role);
    if (step.index === current) item.classList.add('is-current');
    else if (step.index < current) item.classList.add('is-past');
    if (step.index === animateIndex) item.classList.add('is-new');
    if (lanes.length) {
      item.style.gridColumn = String(laneIndex.get(step.lane) + 1);
      item.style.gridRow = String(step.index + 1);
    }

    const box = el('button', 'flow-box');
    box.type = 'button';
    box.setAttribute('aria-current', step.index === current ? 'step' : 'false');
    const number = el('span', 'flow-number', String(step.index));
    number.setAttribute('aria-hidden', 'true');
    const text = el('span', 'flow-text');
    text.append(
      el('span', 'flow-title', step.title),
      el('span', 'flow-role', roles[step.role] ? roles[step.role].label : step.role),
    );
    box.append(number, text);
    box.addEventListener('click', () => onSelect(step.index));
    item.append(box);

    if (step.options.length) {
      const chips = el('div', 'fork-options');
      chips.setAttribute('role', 'group');
      chips.setAttribute('aria-label', `Options for step ${step.index}`);
      step.options.forEach((option) => {
        const chip = el('button', 'fork-chip', option.title);
        chip.type = 'button';
        const selected = step.index === current && option.key === optionKey;
        chip.setAttribute('aria-pressed', String(selected));
        if (option.recommended) {
          chip.classList.add('is-recommended');
          chip.title = 'The rest of the walkthrough continues with this option';
        }
        chip.addEventListener('click', () => onSelect(step.index, option.key));
        chips.append(chip);
      });
      item.append(chips);
    }
    list.append(item);
  });

  if (lanes.length) {
    // Lane layout puts consecutive steps in different columns, so connectors
    // are drawn after layout, from the boxes' real positions.
    requestAnimationFrame(() => drawConnectors(list));
  }
}

function drawConnectors(list) {
  list.querySelectorAll('.lane-connectors').forEach((node) => node.remove());
  const boxes = [...list.querySelectorAll('.flow-step')].map((item) => item.getBoundingClientRect());
  const origin = list.getBoundingClientRect();
  if (!boxes.length || !boxes[0].width) return; // not laid out (e.g. headless)

  const layer = svg('svg', {
    class: 'lane-connectors',
    width: origin.width,
    height: origin.height,
    'aria-hidden': 'true',
  });
  for (let i = 1; i < boxes.length; i += 1) {
    const from = boxes[i - 1];
    const to = boxes[i];
    const x1 = from.left + Math.min(28, from.width / 2) - origin.left;
    const y1 = from.bottom - origin.top;
    const x2 = to.left + Math.min(28, to.width / 2) - origin.left;
    const y2 = to.top - origin.top;
    const mid = y1 + (y2 - y1) / 2;
    layer.append(svg('path', { d: `M${x1},${y1} V${mid} H${x2} V${y2 - 4}` }));
  }
  list.append(layer);
}
