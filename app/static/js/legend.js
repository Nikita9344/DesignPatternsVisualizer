// The colour legend: one entry per role, straight from the API.

import { el, paintRole } from './text.js';

export function renderLegend(list, roles) {
  list.replaceChildren();
  Object.entries(roles).forEach(([role, info]) => {
    const item = el('li', 'legend-item');
    const swatch = el('span', 'swatch');
    paintRole(swatch, role);
    swatch.setAttribute('aria-hidden', 'true');

    const text = el('span', 'legend-text');
    text.append(el('span', 'legend-label', info.label), el('span', 'legend-meaning', info.meaning));
    item.append(swatch, text);
    list.append(item);
  });
}
