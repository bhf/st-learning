import { visit } from 'unist-util-visit';

const ESCAPE = {
	'&': '&amp;',
	'<': '&lt;',
	'>': '&gt;',
	'"': '&quot;',
	"'": '&#39;',
};

const escapeHtml = (value) => value.replace(/[&<>"']/g, (char) => ESCAPE[char]);

/**
 * Turns ```mermaid fenced blocks into the markup the client-side renderer
 * expects, before Shiki gets a chance to syntax-highlight them into spans.
 *
 * Shiki rewrites every code fence into `<pre class="astro-code">` with the
 * source split across `<span class="line">` elements, which leaves nothing for
 * Mermaid to parse. Replacing the node with raw HTML here keeps the diagram
 * source intact as the text content of `pre.mermaid`.
 */
export function remarkMermaid() {
	return (tree) => {
		visit(tree, 'code', (node, index, parent) => {
			if (node.lang !== 'mermaid' || !parent || index === null) return;

			parent.children[index] = {
				type: 'html',
				value: `<div class="diagram"><pre class="mermaid">${escapeHtml(node.value)}</pre></div>`,
			};
		});
	};
}
