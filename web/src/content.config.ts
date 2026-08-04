import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';

import { COURSES_GLOB_BASE } from './lib/paths';

/**
 * Lesson prose.
 *
 * Loaded straight out of the pipeline's `courses/` tree so Astro handles the
 * Markdown rendering and syntax highlighting. The files carry no frontmatter —
 * titles, outcomes and ordering all come from the YAML artefacts — so there is
 * no schema to declare. The id is the path relative to `courses/` without its
 * extension, which is what `courses.ts` reconstructs from `course.yaml`.
 */
const lessons = defineCollection({
  loader: glob({
    base: COURSES_GLOB_BASE,
    pattern: '*/modules/*/*.md',
    generateId: ({ entry }) => entry.replace(/\.md$/i, ''),
  }),
});

export const collections = { lessons };
