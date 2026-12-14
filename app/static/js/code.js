// The code panel: one tab per Java file, changed lines tinted in the step's
// colour, and the line a trace message is executing marked.

import { highlightJava } from './highlight.js';
import { el } from './text.js';

/** Build the <pre> for one file. */
export function renderCode(source, changedLines, execLines = new Set()) {
  const changed = new Set(changedLines);
  const pre = el('pre', 'code');
  pre.setAttribute('tabindex', '0');
  pre.setAttribute('aria-label', 'Java source');

  highlightJava(source.replace(/\n+$/, '')).forEach((tokens, position) => {
    const lineNumber = position + 1;
    const line = el('span', 'code-line');
    if (changed.has(lineNumber)) line.classList.add('is-new');
    if (execLines.has(lineNumber)) line.classList.add('is-exec');

    const gutter = el('span', 'line-no', String(lineNumber));
    gutter.setAttribute('aria-hidden', 'true');
    line.append(gutter);

    const content = document.createElement('span');
    tokens.forEach((token) => {
      if (token.cls) content.append(el('span', token.cls, token.text));
      else content.append(document.createTextNode(token.text));
    });
    if (!tokens.length) content.append(document.createTextNode(' '));
    line.append(content);
    pre.append(line);
  });
  return pre;
}

/**
 * File tabs plus the selected file's code.
 * @param {object} options
 * @param {Array} options.files         [{name, source, changed_lines}]
 * @param {string} options.selected     file name to show
 * @param {Map} options.execLines       file name -> Set of executing line numbers
 * @param {Function} options.onSelect   called with a file name
 */
export function renderFiles(container, { files, selected, execLines, onSelect }) {
  container.replaceChildren();
  const file = files.find((candidate) => candidate.name === selected) || files[0];

  if (files.length > 1) {
    const tabs = el('div', 'file-tabs');
    tabs.setAttribute('role', 'tablist');
    tabs.setAttribute('aria-label', 'Java files');
    files.forEach((candidate) => {
      const tab = el('button', 'file-tab', candidate.name);
      tab.type = 'button';
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-selected', String(candidate === file));
      if (candidate.changed_lines.length) {
        tab.classList.add('is-changed');
        tab.title = 'Changed in this step';
      }
      if (execLines.has(candidate.name)) tab.classList.add('is-exec');
      tab.addEventListener('click', () => onSelect(candidate.name));
      tabs.append(tab);
    });
    container.append(tabs);
  } else {
    container.append(el('div', 'file-name', file.name));
  }

  container.append(
    renderCode(file.source, file.changed_lines, execLines.get(file.name) || new Set()),
  );
  return file.name;
}
