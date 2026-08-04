// @ts-check

import mdx from '@astrojs/mdx';
import sitemap from '@astrojs/sitemap';
import { defineConfig, fontProviders } from 'astro/config';

import { remarkMermaid } from './src/lib/remark-mermaid.mjs';

// https://astro.build/config
// `site` and `base` can be overridden at build time (the GitHub Pages workflow
// supplies the values reported by `actions/configure-pages`).
export default defineConfig({
	site: process.env.SITE || 'https://bhf.github.io',
	base: process.env.BASE_PATH || '/stay-learning',
	integrations: [mdx(), sitemap()],
	markdown: {
		remarkPlugins: [remarkMermaid],
	},
	fonts: [
		{
			provider: fontProviders.local(),
			name: 'Atkinson',
			cssVariable: '--font-atkinson',
			fallbacks: ['sans-serif'],
			options: {
				variants: [
					{
						src: ['./src/assets/fonts/atkinson-regular.woff'],
						weight: 400,
						style: 'normal',
						display: 'swap',
					},
					{
						src: ['./src/assets/fonts/atkinson-bold.woff'],
						weight: 700,
						style: 'normal',
						display: 'swap',
					},
				],
			},
		},
	],
});
