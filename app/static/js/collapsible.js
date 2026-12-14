// Collapsible sections: native <details>, closed by default, with each
// reader's open/closed choice remembered across visits. Storage can be
// unavailable (private mode, strict settings), so every access is guarded.

const PREFIX = 'collapsed:';

function read(key) {
  try {
    return window.localStorage.getItem(PREFIX + key);
  } catch (error) {
    return null;
  }
}

function write(key, open) {
  try {
    window.localStorage.setItem(PREFIX + key, open ? 'open' : 'closed');
  } catch (error) {
    // Not fatal: the choice just will not survive a reload.
  }
}

export function initCollapsibles(root = document) {
  root.querySelectorAll('details.collapsible[data-key]').forEach((section) => {
    const key = section.dataset.key;
    section.open = read(key) === 'open';
    section.addEventListener('toggle', () => write(key, section.open));
  });
}
