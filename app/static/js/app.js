// Wires the API to the generic renderers and owns all of the app's state:
// which pattern is open, how far through it the reader is, which fork option
// and which file they are looking at. Nothing here is specific to a pattern.

import { fetchPattern, fetchPatterns, fetchRoles } from './api.js';
import { initCollapsibles } from './collapsible.js';
import { renderDetail } from './detail.js';
import { renderFacts } from './facts.js';
import { renderLegend } from './legend.js';
import { renderStage } from './stage.js';
import { el } from './text.js';
import { initTheme } from './theme.js';
import { renderTimeline } from './timeline.js';

const dom = {
  main: document.getElementById('main'),
  tabs: document.getElementById('tabs'),
  name: document.getElementById('pattern-name'),
  category: document.getElementById('pattern-category'),
  intent: document.getElementById('pattern-intent'),
  whenToUse: document.getElementById('when-to-use'),
  furtherReading: document.getElementById('further-reading'),
  referenceLink: document.getElementById('reference-link'),
  exampleNote: document.getElementById('example-note'),
  exampleLink: document.getElementById('example-link'),
  stage: {
    canvas: document.getElementById('stage-canvas'),
    caption: document.getElementById('stage-caption'),
    text: document.getElementById('stage-text'),
  },
  flowchart: document.getElementById('flowchart'),
  detail: document.getElementById('step-detail'),
  facts: document.getElementById('facts'),
  legend: document.getElementById('legend-list'),
  progress: document.getElementById('progress'),
  back: document.getElementById('btn-back'),
  next: document.getElementById('btn-next'),
  reset: document.getElementById('btn-reset'),
  pitfallsSection: document.getElementById('pitfalls-section'),
  pitfallsList: document.getElementById('pitfalls-list'),
  relatedSection: document.getElementById('related-section'),
  relatedList: document.getElementById('related-list'),
};

const state = {
  roles: {},
  summaries: [],
  pattern: null,
  // Progress is kept per pattern, so switching tabs and coming back keeps place.
  revealedById: new Map(),
  // Chosen fork option per pattern and step; absent means the recommended one.
  optionByStep: new Map(),
  current: 1,
  file: null, // null: pick the most relevant file for the step automatically
  animateIndex: null,
};

const CATEGORY_LABELS = {
  creational: 'Creational',
  structural: 'Structural',
  behavioral: 'Behavioral',
};

/* ---------- Derived state ---------- */

const revealed = () => state.revealedById.get(state.pattern.id) || 1;
const setRevealed = (count) => state.revealedById.set(state.pattern.id, count);
const currentStep = () => state.pattern.steps[state.current - 1];
const optionKey = (step) => `${state.pattern.id}:${step.index}`;

function selectedOption(step) {
  if (!step.options.length) return null;
  const chosen = state.optionByStep.get(optionKey(step));
  return step.options.find((o) => o.key === chosen) || step.options.find((o) => o.recommended);
}

function previousUpto(step) {
  return step.index > 1 ? state.pattern.steps[step.index - 2].trace_upto : 0;
}

/** Lines the trace messages revealed by this step are executing, per file. */
function executingLines(step) {
  const lines = new Map();
  if (step.reveal !== 'trace') return lines;
  state.pattern.trace.messages.slice(previousUpto(step), step.trace_upto).forEach((message) => {
    if (!message.code_ref) return;
    const { file, line } = message.code_ref;
    if (!lines.has(file)) lines.set(file, new Set());
    lines.get(file).add(line);
  });
  return lines;
}

/**
 * The file worth showing first: the one the reader picked, else where code is
 * running, else the file this step changed most, else the first file.
 */
function defaultFile(files, execLines) {
  if (state.file && files.some((f) => f.name === state.file)) return state.file;
  const running = files.find((f) => execLines.has(f.name));
  if (running) return running.name;
  const most = files.reduce(
    (best, f) => (f.changed_lines.length > best.changed_lines.length ? f : best),
    files[0],
  );
  return most.name;
}

/* ---------- URL ---------- */

function readHash() {
  const match = window.location.hash.match(/^#([a-z0-9-]+)(?:\/(\d+))?$/);
  if (!match) return { id: null, step: null };
  return { id: match[1], step: match[2] ? Number(match[2]) : null };
}

function writeHash() {
  const hash = `#${state.pattern.id}/${state.current}`;
  if (window.location.hash !== hash) window.history.replaceState(null, '', hash);
}

/* ---------- Rendering ---------- */

function renderTabs() {
  dom.tabs.replaceChildren();
  // One row per family, so a family's tabs never wrap into the next one's.
  let row = null;
  state.summaries.forEach((summary) => {
    if (!row || row.dataset.category !== summary.category) {
      row = el('div', 'tab-family');
      row.dataset.category = summary.category;
      row.setAttribute('role', 'presentation');
      const label = el('span', 'tab-category', CATEGORY_LABELS[summary.category] || summary.category);
      label.setAttribute('aria-hidden', 'true');
      row.append(label);
      dom.tabs.append(row);
    }
    const tab = el('button', 'tab', summary.name);
    tab.type = 'button';
    tab.id = `tab-${summary.id}`;
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-selected', String(state.pattern && summary.id === state.pattern.id));
    tab.title = summary.intent;
    tab.addEventListener('click', () => selectPattern(summary.id));
    row.append(tab);
  });
}

function fillList(list, items, build) {
  list.replaceChildren(...items.map(build));
}

function renderPatternMeta() {
  const pattern = state.pattern;
  document.title = `${pattern.name} — Design Patterns Visualizer`;
  dom.name.textContent = pattern.name;
  dom.category.textContent = CATEGORY_LABELS[pattern.category] || pattern.category;
  dom.intent.textContent = pattern.intent;
  dom.referenceLink.href = pattern.reference_url;
  dom.exampleNote.hidden = !pattern.example_url;
  if (pattern.example_url) dom.exampleLink.href = pattern.example_url;

  fillList(dom.whenToUse, pattern.when_to_use, (text) => el('li', '', text));
  fillList(dom.furtherReading, pattern.further_reading, (text) => el('li', '', text));
  fillList(dom.pitfallsList, pattern.pitfalls, (text) => el('li', '', text));

  const built = new Set(state.summaries.map((s) => s.id));
  fillList(dom.relatedList, pattern.related, (related) => {
    const item = el('li', 'related-item');
    if (built.has(related.pattern_id)) {
      const link = el('a', 'related-name', related.name);
      link.href = `#${related.pattern_id}`;
      link.addEventListener('click', (event) => {
        event.preventDefault();
        selectPattern(related.pattern_id);
      });
      item.append(link);
    } else {
      item.append(el('span', 'related-name', related.name), el('span', 'related-soon', 'coming soon'));
    }
    item.append(el('span', 'related-text', related.distinction));
    return item;
  });
}

function render() {
  const pattern = state.pattern;
  const step = currentStep();
  const option = selectedOption(step);
  const count = revealed();
  const total = pattern.steps.length;
  const execLines = executingLines(step);
  const files = option ? option.files : step.files;

  renderTimeline(dom.flowchart, {
    pattern,
    revealed: count,
    current: state.current,
    roles: state.roles,
    optionKey: option ? option.key : null,
    animateIndex: state.animateIndex,
    onSelect: (index, key) => {
      if (key) state.optionByStep.set(optionKey(pattern.steps[index - 1]), key);
      showStep(index);
    },
  });
  state.animateIndex = null;

  renderStage(dom.stage, { pattern, step, option, previousUpto: previousUpto(step) });

  state.file = renderDetail(dom.detail, {
    step,
    option,
    roles: state.roles,
    file: defaultFile(files, execLines),
    execLines,
    onOption: (key) => {
      state.optionByStep.set(optionKey(step), key);
      render();
    },
    onFile: (name) => {
      state.file = name;
      render();
    },
  });

  renderFacts(dom.facts, { pattern, current: state.current });

  dom.progress.textContent = `Step ${state.current} of ${total}`;
  dom.back.disabled = state.current <= 1;
  dom.next.disabled = count >= total && state.current >= total;
  dom.next.textContent = count >= total && state.current >= total ? 'Done' : 'Next →';
  const finished = count >= total;
  dom.pitfallsSection.hidden = !finished || !pattern.pitfalls.length;
  dom.relatedSection.hidden = !finished || !pattern.related.length;

  document.querySelectorAll('.tab').forEach((tab) => {
    tab.setAttribute('aria-selected', String(tab.id === `tab-${pattern.id}`));
  });
  writeHash();
}

/* ---------- Actions ---------- */

function showStep(index) {
  state.current = index;
  state.file = null;
  render();
}

function next() {
  const total = state.pattern.steps.length;
  const count = revealed();
  if (state.current < count) {
    state.current += 1;
  } else if (count < total) {
    setRevealed(count + 1);
    state.current = count + 1;
    state.animateIndex = count + 1;
  } else {
    return;
  }
  state.file = null;
  render();
}

function back() {
  if (state.current > 1) showStep(state.current - 1);
}

function reset() {
  setRevealed(1);
  showStep(1);
}

async function selectPattern(patternId, requestedStep = null) {
  state.pattern = await fetchPattern(patternId);
  const total = state.pattern.steps.length;
  if (requestedStep !== null) {
    const step = Math.min(Math.max(requestedStep, 1), total);
    setRevealed(Math.max(step, revealed()));
    state.current = step;
  } else {
    state.current = Math.min(revealed(), total);
  }
  state.file = null;
  renderPatternMeta();
  render();
}

function onKeyDown(event) {
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(event.target.tagName);
  if (typing || event.metaKey || event.ctrlKey || event.altKey) return;
  if (event.key === 'ArrowRight') {
    event.preventDefault();
    next();
  } else if (event.key === 'ArrowLeft') {
    event.preventDefault();
    back();
  } else if (event.key === 'r' || event.key === 'R') {
    reset();
  }
}

function showFatalError(error) {
  dom.detail.replaceChildren(el('p', 'placeholder', `Could not load patterns: ${error.message}`));
}

async function init() {
  try {
    const [roles, summaries] = await Promise.all([fetchRoles(), fetchPatterns()]);
    state.roles = roles;
    state.summaries = summaries;
    renderLegend(dom.legend, roles);

    const requested = readHash();
    const known = summaries.some((summary) => summary.id === requested.id);
    renderTabs();
    await selectPattern(known ? requested.id : summaries[0].id, known ? requested.step : null);
    renderTabs();

    dom.next.addEventListener('click', next);
    dom.back.addEventListener('click', back);
    dom.reset.addEventListener('click', reset);
    document.addEventListener('keydown', onKeyDown);
  } catch (error) {
    showFatalError(error);
  } finally {
    dom.main.setAttribute('aria-busy', 'false');
  }
}

initTheme();
initCollapsibles();
init();
