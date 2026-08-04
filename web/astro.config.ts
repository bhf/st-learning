import { fileURLToPath } from 'node:url';
import { defineConfig } from 'astro/config';

import { SHIKI_CONFIG } from './src/lib/shiki';
import { watchCourses } from './src/lib/watch-courses';

/**
 * The pipeline's `courses/` directory, resolved from this config file rather than
 * from `process.cwd()` so the path is stable no matter where `astro` is invoked
 * from, and injected as a compile-time constant so it survives bundling.
 */
const COURSES_DIR = fileURLToPath(new URL('../courses', import.meta.url));

export default defineConfig({
  output: 'static',
  markdown: {
    shikiConfig: SHIKI_CONFIG,
  },
  vite: {
    define: {
      __COURSES_DIR__: JSON.stringify(COURSES_DIR),
    },
    plugins: [watchCourses(COURSES_DIR)],
    server: {
      // `courses/` sits outside this project's root, so the dev server has to be
      // told it may read it.
      fs: { allow: ['..'] },
    },
  },
});
