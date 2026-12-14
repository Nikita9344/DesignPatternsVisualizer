// Small DOM helpers shared by the renderers.

/** Append prose to `container`, turning `backticked` spans into <code>. */
export function appendProse(container, prose) {
  prose.split(/(`[^`]+`)/).forEach((chunk) => {
    if (chunk.startsWith('`') && chunk.endsWith('`') && chunk.length > 2) {
      const code = document.createElement('code');
      code.textContent = chunk.slice(1, -1);
      container.append(code);
    } else if (chunk) {
      container.append(document.createTextNode(chunk));
    }
  });
}

/** Create an element with a class and optional text. */
export function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

/** Point an element's role-colour variables at a role. Everything coloured reads these. */
export function paintRole(node, role) {
  node.style.setProperty('--box-fill', `var(--role-${role}-fill)`);
  node.style.setProperty('--box-line', `var(--role-${role}-line)`);
}

const SVG_NS = 'http://www.w3.org/2000/svg';

/** Create an SVG element with attributes. */
export function svg(tag, attrs = {}, text) {
  const node = document.createElementNS(SVG_NS, tag);
  Object.entries(attrs).forEach(([name, value]) => {
    if (value !== undefined && value !== null) node.setAttribute(name, String(value));
  });
  if (text !== undefined) node.textContent = text;
  return node;
}

// Diagrams use a monospace font, so text width is a function of length and the
// layout needs no DOM measurement (which also keeps it testable headlessly).
export const MONO_CHAR = 6.7; // px per character at the 11px diagram font
export const textWidth = (text) => text.length * MONO_CHAR;
