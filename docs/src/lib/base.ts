/**
 * Helpers for building links that survive a non-root `base` (GitHub Pages
 * serves this site from `/<repo>/`).
 */

/** The configured base path, without a trailing slash. `''` when the site is at the root. */
export const BASE = import.meta.env.BASE_URL.replace(/\/+$/, '');

/** Prefixes a root-relative path with the configured base path. */
export function withBase(path: string): string {
	return `${BASE}${path.startsWith('/') ? path : `/${path}`}`;
}

/** Strips the configured base path from a pathname, e.g. for active-link checks. */
export function stripBase(pathname: string): string {
	if (BASE && pathname.startsWith(BASE)) {
		return pathname.slice(BASE.length) || '/';
	}
	return pathname;
}
