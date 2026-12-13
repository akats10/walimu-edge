import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizeMath } from '../app/math-format.mjs';

test('normalizes common inline and display LaTeX delimiters', () => {
  assert.equal(normalizeMath(String.raw`Inline \(x^2\).`), 'Inline $x^2$.');
  assert.equal(normalizeMath(String.raw`\[\frac{m}{V}\]`), '\n\n$$\n\\frac{m}{V}\n$$\n\n');
});
test('preserves native Markdown math and code examples', () => {
  const input = '$x^2$\n\n`\\(code\\)`\n\n```text\n\\[code\\]\n```';
  assert.equal(normalizeMath(input), input);
});
test('preserves unfinished delimiters', () => {
  assert.equal(normalizeMath(String.raw`Incomplete \(x`), String.raw`Incomplete \(x`);
});
