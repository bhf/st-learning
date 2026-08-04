import { createSatteriMarkdownProcessor } from '@astrojs/markdown-satteri';

import { SHIKI_CONFIG } from './shiki';

/**
 * Markdown rendering for prose held in YAML.
 *
 * Quiz prompts, exercise tasks and solutions are Markdown, not plain text: the
 * pipeline writes fenced code blocks and inline code into them, and a question
 * about a diff is unreadable without them. This renders those fields through
 * the same processor and the same Shiki themes Astro uses for lesson Markdown,
 * so a code block in a quiz looks like a code block in the lesson above it.
 *
 * The input is repository content produced by the authoring agents, so it is
 * trusted exactly as far as the lesson `.md` files already are — raw HTML in a
 * YAML string would reach the page, just as it would in a lesson.
 */

let processor: Promise<{ render: (content: string) => Promise<{ code: string }> }> | null = null;

function getProcessor() {
  processor ??= createSatteriMarkdownProcessor({ shikiConfig: SHIKI_CONFIG });
  return processor;
}

/** An opening ```mermaid fence through its closing fence. */
const MERMAID_FENCE = /^```mermaid[^\n]*\n([\s\S]*?)^```[ \t]*$/gm;
/**
 * Stands in for a diagram while the Markdown is rendered. Lower case and
 * letters only, so no processor decides it is a word worth touching, and
 * distinctive enough that it cannot collide with lesson prose.
 */
const DIAGRAM_TOKEN = 'stcoursediagramplaceholder';

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

/**
 * Pull the Mermaid blocks out before rendering and put the markup back after.
 *
 * Shiki would otherwise highlight a diagram as source code, which is what it
 * looks like and not what it is. Leaving the definition in the page as text and
 * drawing it in the browser also keeps the lesson file the single copy: nothing
 * is pre-rendered to an image that could fall out of step with it.
 */
function liftDiagrams(source: string): { text: string; diagrams: string[] } {
  const diagrams: string[] = [];
  const text = source.replace(MERMAID_FENCE, (_match, body: string) => {
    diagrams.push(body.replace(/\s+$/, ''));
    return `${DIAGRAM_TOKEN}${diagrams.length - 1}`;
  });
  return { text, diagrams };
}

function restoreDiagrams(html: string, diagrams: string[]): string {
  return diagrams.reduce((carry, diagram, index) => {
    const figure = `<div class="diagram"><pre class="mermaid">${escapeHtml(diagram)}</pre></div>`;
    const token = `${DIAGRAM_TOKEN}${index}`;
    // The placeholder is a paragraph of its own by the time it is rendered, and a
    // block element inside a `<p>` would be reparented by the browser.
    return carry.replace(new RegExp(`<p>\\s*${token}\\s*</p>|${token}`), figure);
  }, html);
}

/**
 * Render a YAML prose field to block-level HTML: paragraphs, lists, code blocks.
 */
export async function renderMarkdown(text?: string | null): Promise<string> {
  const source = (text ?? '').trim();
  if (!source) return '';
  const { text: lifted, diagrams } = liftDiagrams(source);
  const { code } = await (await getProcessor()).render(lifted);
  return diagrams.length ? restoreDiagrams(code, diagrams) : code;
}

/**
 * Render a YAML prose field for somewhere a paragraph cannot go — a `<label>`,
 * a table cell, a list item that is already styled as one line.
 *
 * A single paragraph loses its wrapper. Anything longer keeps its structure,
 * because dropping the wrappers there would run the text together.
 */
export async function renderInlineMarkdown(text?: string | null): Promise<string> {
  const html = (await renderMarkdown(text)).trim();
  const single = /^<p>([\s\S]*)<\/p>$/.exec(html);
  return single && !single[1].includes('<p>') ? single[1] : html;
}
