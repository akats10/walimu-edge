// Normalize common model delimiters without changing code spans or fenced code.
export function normalizeMath(text) {
  return text.split(/(```[\s\S]*?(?:```|$)|`[^`\n]*`)/g).map((part, i) => {
    if (i % 2) return part;
    return part.replace(/\\\[([\s\S]+?)\\\]/g, (_, math) => '\n\n$$\n' + math.trim() + '\n$$\n\n')
      .replace(/\\\(([^\n]+?)\\\)/g, (_, math) => '$' + math.trim() + '$');
  }).join('');
}
