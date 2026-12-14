// The detail card: what the current step does and why, the option switcher
// at a fork, and the code as it stands after the step.

import { renderFiles } from './code.js';
import { appendProse, el, paintRole } from './text.js';

/**
 * @param {HTMLElement} card
 * @param {object} options
 * @param {object} options.step
 * @param {?object} options.option     the option being viewed, at a fork
 * @param {object} options.roles
 * @param {?string} options.file       file to show
 * @param {Map} options.execLines      file -> Set(lines) executing now
 * @param {Function} options.onOption  called with an option key
 * @param {Function} options.onFile    called with a file name
 * @returns {string} the file actually shown
 */
export function renderDetail(card, { step, option, roles, file, execLines, onOption, onFile }) {
  card.replaceChildren();
  paintRole(card, step.role);

  const info = roles[step.role] || { label: step.role, meaning: '' };
  const role = el('span', 'detail-role', info.label);
  role.title = info.meaning;
  const title = el('h4', 'detail-title', `${step.index}. ${step.title}`);
  const why = el('p', 'detail-why');
  appendProse(why, step.explanation);
  card.append(role, title, why);

  if (step.options.length) {
    const switcher = el('div', 'option-switcher');
    switcher.setAttribute('role', 'group');
    switcher.setAttribute('aria-label', 'Compare the options');
    step.options.forEach((candidate) => {
      const button = el('button', 'option-button', candidate.title);
      button.type = 'button';
      button.setAttribute('aria-pressed', String(candidate.key === option.key));
      if (candidate.recommended) button.classList.add('is-recommended');
      button.addEventListener('click', () => onOption(candidate.key));
      switcher.append(button);
    });

    const note = el('div', 'option-note');
    const badge = el(
      'span',
      `option-badge${option.recommended ? ' is-recommended' : ''}`,
      option.recommended ? 'Used from here on' : 'For comparison',
    );
    const text = el('p', 'option-text');
    appendProse(text, option.explanation);
    note.append(badge, text);
    card.append(switcher, note);
  }

  const files = option ? option.files : step.files;
  const changedFiles = files.filter((f) => f.changed_lines.length).length;
  const changedLines = files.reduce((sum, f) => sum + f.changed_lines.length, 0);
  const heading = el('div', 'code-heading');
  heading.append(
    el('span', '', step.reveal === 'trace' ? 'Code running now' : 'Java after this step'),
    el(
      'span',
      '',
      step.reveal === 'trace'
        ? 'executing lines marked ▸'
        : changedLines
          ? `${changedLines} line${changedLines === 1 ? '' : 's'} changed`
            + (files.length > 1 ? ` in ${changedFiles} file${changedFiles === 1 ? '' : 's'}` : '')
          : 'no code change',
    ),
  );
  const holder = el('div', 'code-files');
  card.append(heading, holder);
  return renderFiles(holder, { files, selected: file, execLines, onSelect: onFile });
}
