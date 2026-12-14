// The stage: the one picture for the current step. Which renderer draws it is
// decided by the step's `reveal`, so no pattern needs its own UI.

import { renderGraph } from './graph.js';
import { renderSequence } from './sequence.js';

// A diagram a little wider than the stage is scaled down to fit; one much
// wider (on a phone, say) keeps its size and scrolls, because shrinking it
// further would make the text unreadable.
const MIN_SCALE = 0.7;
let lastCanvas = null;

function fitToStage(canvas) {
  const diagram = canvas.querySelector('svg');
  const available = canvas.clientWidth;
  if (!diagram || !available) return;
  const natural = Number(diagram.getAttribute('width'));
  const keepNatural = natural <= available || available / natural < MIN_SCALE;
  diagram.style.width = keepNatural ? '' : `${available}px`;
  diagram.style.height = keepNatural ? '' : 'auto';
}

window.addEventListener('resize', () => {
  if (lastCanvas) fitToStage(lastCanvas);
});

/**
 * @param {object} dom      {canvas, caption, text}
 * @param {object} options  {pattern, step, option, previousUpto}
 */
export function renderStage(dom, { pattern, step, option, previousUpto }) {
  let lines;
  if (step.reveal === 'trace') {
    lines = renderSequence(dom.canvas, pattern.trace, {
      upto: step.trace_upto,
      from: previousUpto,
      role: step.role,
    });
    const total = pattern.trace.messages.length;
    dom.caption.textContent = `Running the program: messages ${previousUpto + 1}–${step.trace_upto} of ${total}`;
  } else if (step.reveal === 'states') {
    lines = renderGraph(dom.canvas, pattern.state_machine, { role: step.role });
    dom.caption.textContent = 'State machine';
  } else {
    const graph = option ? option.structure : step.structure;
    lines = renderGraph(dom.canvas, graph, { role: step.role });
    dom.caption.textContent = option
      ? `Class structure with “${option.title}”`
      : `Class structure after step ${step.index}`;
  }
  lastCanvas = dom.canvas;
  fitToStage(dom.canvas);
  dom.canvas.setAttribute('aria-label', dom.caption.textContent);
  dom.text.replaceChildren(
    ...lines.map((line) => {
      const item = document.createElement('li');
      item.textContent = line;
      return item;
    }),
  );
}
