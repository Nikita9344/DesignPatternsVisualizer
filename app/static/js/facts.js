// The must-know checklist. A fact ticks once a step at or before the current
// one has taught it; facts taught by the current step are marked as new.
// Facts still to come sit in a collapsed list, so the checklist grows with
// the walkthrough instead of front-loading everything.

import { appendProse, el } from './text.js';

function factItem(fact, { taught, now }) {
  const item = el('li', 'fact');
  if (taught) item.classList.add('is-taught');
  if (now) item.classList.add('is-now');
  const mark = el('span', 'fact-mark', taught ? '✓' : '');
  mark.setAttribute('aria-hidden', 'true');
  const text = el('span', 'fact-text');
  appendProse(text, fact.text);
  item.append(mark, text);
  return item;
}

export function renderFacts(section, { pattern, current }) {
  const list = section.querySelector('#facts-list');
  const heading = section.querySelector('#facts-heading');
  section.querySelector('.facts-upcoming')?.remove();

  const taught = new Set();
  pattern.steps.slice(0, current).forEach((step) => step.teaches.forEach((id) => taught.add(id)));
  const now = new Set(pattern.steps[current - 1].teaches);
  const covered = pattern.facts.filter((fact) => taught.has(fact.id));
  const upcoming = pattern.facts.filter((fact) => !taught.has(fact.id));

  heading.textContent = `Key facts · ${covered.length} of ${pattern.facts.length}`;
  list.replaceChildren(
    ...covered.map((fact) => factItem(fact, { taught: true, now: now.has(fact.id) })),
  );

  if (upcoming.length) {
    const more = el('details', 'facts-upcoming');
    more.append(el('summary', '', `${upcoming.length} more to come`));
    const rest = el('ul', 'facts-upcoming-list');
    upcoming.forEach((fact) => rest.append(factItem(fact, { taught: false, now: false })));
    more.append(rest);
    section.append(more);
  }
}
