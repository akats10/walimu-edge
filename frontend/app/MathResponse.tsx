import Markdown from 'react-markdown';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { normalizeMath } from './math-format.mjs';

// All rendering is local. No raw HTML, remote images or clickable model links.
export default function MathResponse({ text }: { text: string }) {
  return <div className="response rich-response">
    <Markdown
      skipHtml
      remarkPlugins={[remarkMath]}
      rehypePlugins={[[rehypeKatex, { trust: false, maxExpand: 100, maxSize: 20 }]]}
      components={{
        a: ({ children }) => <span>{children}</span>,
        img: ({ alt }) => <span>{alt || '[Image omitted]'}</span>,
      }}
    >{normalizeMath(text)}</Markdown>
  </div>;
}
