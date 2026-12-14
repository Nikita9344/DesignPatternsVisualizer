// Light/dark switch.
//
// The inline script in index.html has already set data-theme before first
// paint; this module only wires the switch and remembers the reader's choice.
// Until they choose, the page follows the operating system, live.

const STORAGE_KEY = 'theme';
const root = document.documentElement;
const toggle = document.getElementById('theme-toggle');
const systemQuery = window.matchMedia('(prefers-color-scheme: dark)');

function storedTheme() {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY);
    return value === 'light' || value === 'dark' ? value : null;
  } catch (error) {
    return null; // storage blocked (private mode, strict settings)
  }
}

function remember(theme) {
  try {
    window.localStorage.setItem(STORAGE_KEY, theme);
  } catch (error) {
    // Not fatal: the choice just will not survive a reload.
  }
}

function apply(theme) {
  root.setAttribute('data-theme', theme);
  toggle.setAttribute('aria-checked', String(theme === 'dark'));
}

export function initTheme() {
  apply(root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light');

  toggle.addEventListener('click', () => {
    const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    apply(next);
    remember(next);
  });

  systemQuery.addEventListener('change', (event) => {
    if (storedTheme() === null) apply(event.matches ? 'dark' : 'light');
  });
}
