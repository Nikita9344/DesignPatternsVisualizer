// A small, deliberately conservative Java highlighter.
//
// It exists so the code panel reads like code without pulling in a syntax
// library (and therefore a build step). Strings and comments are consumed
// first, so a keyword inside a string is never mistaken for a keyword.

const KEYWORDS = new Set([
  'abstract', 'assert', 'boolean', 'break', 'byte', 'case', 'catch', 'char',
  'class', 'const', 'continue', 'default', 'do', 'double', 'else', 'enum',
  'extends', 'final', 'finally', 'float', 'for', 'goto', 'if', 'implements',
  'import', 'instanceof', 'int', 'interface', 'long', 'native', 'new',
  'package', 'private', 'protected', 'public', 'return', 'short', 'static',
  'strictfp', 'super', 'switch', 'synchronized', 'this', 'throw', 'throws',
  'transient', 'try', 'void', 'volatile', 'while', 'var', 'record', 'sealed',
  'true', 'false', 'null',
]);

const IDENT_START = /[A-Za-z_$]/;
const IDENT_PART = /[A-Za-z0-9_$]/;

function classify(word) {
  if (KEYWORDS.has(word)) return 'tok-key';
  if (/^[A-Z]/.test(word)) return 'tok-typ';
  return null;
}

// Tokenize one line. `inBlockComment` carries /* ... */ state between lines.
function tokenizeLine(line, inBlockComment) {
  const tokens = [];
  let index = 0;
  let plain = '';

  const flushPlain = () => {
    if (plain) {
      tokens.push({ cls: null, text: plain });
      plain = '';
    }
  };

  if (inBlockComment) {
    const end = line.indexOf('*/');
    if (end === -1) {
      return { tokens: [{ cls: 'tok-com', text: line }], inBlockComment: true };
    }
    tokens.push({ cls: 'tok-com', text: line.slice(0, end + 2) });
    index = end + 2;
    inBlockComment = false;
  }

  while (index < line.length) {
    const char = line[index];
    const next = line[index + 1];

    if (char === '/' && next === '/') {
      flushPlain();
      tokens.push({ cls: 'tok-com', text: line.slice(index) });
      index = line.length;
      continue;
    }

    if (char === '/' && next === '*') {
      flushPlain();
      const end = line.indexOf('*/', index + 2);
      if (end === -1) {
        tokens.push({ cls: 'tok-com', text: line.slice(index) });
        return { tokens, inBlockComment: true };
      }
      tokens.push({ cls: 'tok-com', text: line.slice(index, end + 2) });
      index = end + 2;
      continue;
    }

    if (char === '"' || char === "'") {
      flushPlain();
      let cursor = index + 1;
      while (cursor < line.length) {
        if (line[cursor] === '\\') {
          cursor += 2;
          continue;
        }
        if (line[cursor] === char) {
          cursor += 1;
          break;
        }
        cursor += 1;
      }
      tokens.push({ cls: 'tok-str', text: line.slice(index, cursor) });
      index = cursor;
      continue;
    }

    if (IDENT_START.test(char)) {
      let cursor = index + 1;
      while (cursor < line.length && IDENT_PART.test(line[cursor])) cursor += 1;
      const word = line.slice(index, cursor);
      const cls = classify(word);
      if (cls) {
        flushPlain();
        tokens.push({ cls, text: word });
      } else {
        plain += word;
      }
      index = cursor;
      continue;
    }

    plain += char;
    index += 1;
  }

  flushPlain();
  return { tokens, inBlockComment };
}

/**
 * Split Java source into lines of tokens.
 * @returns {Array<Array<{cls: ?string, text: string}>>}
 */
export function highlightJava(source) {
  let inBlockComment = false;
  return source.split('\n').map((line) => {
    const result = tokenizeLine(line, inBlockComment);
    inBlockComment = result.inBlockComment;
    return result.tokens;
  });
}
