/**
 * Regenerates the Open Graph / Twitter social card at `public/og.png`.
 *
 * The card mirrors the landing-page hero — same gradient, same terminal
 * chrome — with a simplified, non-rotating prompt. The output is committed
 * so the deployed image never depends on the fonts installed on whatever
 * machine happens to run the build.
 *
 *   npm run og
 */

import { fileURLToPath } from 'node:url';
import path from 'node:path';
import sharp from 'sharp';

const WIDTH = 1200;
const HEIGHT = 630;

/* Dark-scheme literals lifted from the hero in `src/pages/index.astro`. */
const COLORS = {
	gradientFrom: '#0d1117',
	gradientMid: '#16305c',
	gradientTo: '#1f5fbf',
	title: '#ffffff',
	lede: '#c9d9f2',
	terminalName: '#9fb2cc',
	terminalText: '#dbe4f0',
	cmd: '#7fb0ff',
	dim: '#8fa2b8',
	ok: '#6ede9f',
};

const SANS = "'DejaVu Sans', 'Noto Sans', sans-serif";
const MONO = "'DejaVu Sans Mono', 'Noto Sans Mono', monospace";

/* Terminal card geometry. */
const CARD = { x: 140, y: 232, w: 920, h: 320, r: 14 };
const BAR_H = 46;
const BODY_X = CARD.x + 34;
const BODY_TOP = CARD.y + BAR_H + 48;
const LINE_H = 40;

const escapeXml = (value) =>
	String(value).replace(
		/[&<>"']/g,
		(c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' })[c],
	);

/**
 * One terminal line, built from `[text, colour]` runs. Monospace keeps the
 * columns aligned without any per-run x positioning, but only if the renderer
 * is told to keep the padding spaces — hence `xml:space="preserve"`.
 */
const line = (index, runs) => {
	const spans = runs
		.map(([text, fill, bold]) =>
			`<tspan fill="${fill}"${bold ? ' font-weight="700"' : ''}>${escapeXml(text)}</tspan>`,
		)
		.join('');
	return `<text xml:space="preserve" x="${BODY_X}" y="${BODY_TOP + index * LINE_H}" font-family="${MONO}" font-size="25">${spans}</text>`;
};

const terminalLines = [
	line(0, [['/new-course', COLORS.cmd, true]]),
	line(1, [
		['topic     ', COLORS.dim],
		['How an HTTP request actually travels', COLORS.terminalText],
	]),
	line(2, [
		['audience  ', COLORS.dim],
		['junior developers', COLORS.terminalText],
	]),
	line(4, [
		['\u2713 ', COLORS.ok],
		['4 lessons \u00b7 exercises \u00b7 quizzes \u00b7 capstone', COLORS.terminalText],
	]),
	line(5, [['validator: 0 failures', COLORS.dim]]),
].join('\n\t\t');

const dots = [0, 1, 2]
	.map(
		(i) =>
			`<circle cx="${CARD.x + 24 + i * 22}" cy="${CARD.y + BAR_H / 2}" r="6.5" fill="rgb(255 255 255 / 22%)" />`,
	)
	.join('\n\t\t');

const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${WIDTH}" height="${HEIGHT}" viewBox="0 0 ${WIDTH} ${HEIGHT}">
	<defs>
		<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
			<stop offset="0%" stop-color="${COLORS.gradientFrom}" />
			<stop offset="60%" stop-color="${COLORS.gradientMid}" />
			<stop offset="100%" stop-color="${COLORS.gradientTo}" />
		</linearGradient>
		<clipPath id="card-clip">
			<rect x="${CARD.x}" y="${CARD.y}" width="${CARD.w}" height="${CARD.h}" rx="${CARD.r}" />
		</clipPath>
	</defs>

	<rect width="${WIDTH}" height="${HEIGHT}" fill="url(#bg)" />

	<text x="${WIDTH / 2}" y="110" text-anchor="middle" font-family="${SANS}" font-size="78" font-weight="700" letter-spacing="-2" fill="${COLORS.title}">Stay Learning</text>
	<text x="${WIDTH / 2}" y="170" text-anchor="middle" font-family="${SANS}" font-size="31" fill="${COLORS.lede}">One prompt in. A whole course out.</text>

	<g clip-path="url(#card-clip)">
		<rect x="${CARD.x}" y="${CARD.y}" width="${CARD.w}" height="${CARD.h}" fill="rgb(0 0 0 / 32%)" />
		<rect x="${CARD.x}" y="${CARD.y}" width="${CARD.w}" height="${BAR_H}" fill="rgb(255 255 255 / 6%)" />
		<line x1="${CARD.x}" y1="${CARD.y + BAR_H}" x2="${CARD.x + CARD.w}" y2="${CARD.y + BAR_H}" stroke="rgb(255 255 255 / 10%)" stroke-width="1" />
		${dots}
		<text x="${CARD.x + 92}" y="${CARD.y + BAR_H / 2 + 6}" font-family="${MONO}" font-size="18" fill="${COLORS.terminalName}">Copilot Chat</text>
		${terminalLines}
	</g>
	<rect x="${CARD.x}" y="${CARD.y}" width="${CARD.w}" height="${CARD.h}" rx="${CARD.r}" fill="none" stroke="rgb(255 255 255 / 14%)" stroke-width="1.5" />

	<text x="${WIDTH / 2}" y="596" text-anchor="middle" font-family="${MONO}" font-size="20" fill="${COLORS.terminalName}">bhf.github.io/stay-learning</text>
</svg>`;

const out = path.join(
	path.dirname(fileURLToPath(import.meta.url)),
	'..',
	'public',
	'og.png',
);

await sharp(Buffer.from(svg), { density: 96 }).png({ compressionLevel: 9 }).toFile(out);

console.log(`wrote ${out} (${WIDTH}x${HEIGHT})`);
