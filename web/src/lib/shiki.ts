import type { ShikiConfig } from 'astro';

/**
 * Highlighting for every code block on the site.
 *
 * Both light and dark are emitted; Shiki writes the dark colours as
 * `--shiki-dark` custom properties, and `global.css` swaps to them under
 * `prefers-color-scheme: dark`.
 *
 * This is shared because code reaches the page by two routes — lesson Markdown
 * through Astro's own pipeline, and YAML prose fields through
 * [markdown.ts](markdown.ts) — and a quiz whose code block is themed
 * differently from the lesson it follows looks like a bug.
 */
export const SHIKI_CONFIG = {
  themes: { light: 'github-light', dark: 'github-dark' },
  wrap: true,
} satisfies ShikiConfig;
