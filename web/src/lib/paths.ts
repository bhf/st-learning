/**
 * Absolute path to the pipeline's `courses/` directory.
 *
 * Injected by `astro.config.ts` via Vite `define`, so it is a literal by the time
 * this module runs and does not depend on the working directory.
 */
declare const __COURSES_DIR__: string;

export const COURSES_DIR: string = __COURSES_DIR__;

/** The same directory expressed relative to the Astro project root (`web/`). */
export const COURSES_GLOB_BASE = '../courses';
