import fs from 'node:fs';
import path from 'node:path';

import { parse as parseYaml } from 'yaml';
import type { z } from 'astro/zod';

import { COURSES_DIR } from './paths';
import {
  audienceSchema,
  courseManifestSchema,
  curriculumSchema,
  exercisesSchema,
  glossarySchema,
  isPresent,
  outcomesSchema,
  projectSchema,
  quizSchema,
  type Audience,
  type Exercise,
  type Glossary,
  type Outcome,
  type Project,
  type Quiz,
} from './schema';

/**
 * Reads the pipeline's `courses/` tree into the shapes the pages render.
 *
 * This is the only module that touches the filesystem. It treats `courses/` as
 * strictly read-only, and it never throws for bad data: an artefact that is
 * missing, unreadable or the wrong shape becomes `null` plus a warning, so a
 * half-generated course still produces a browsable site.
 */

const SLUG = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

export interface LessonEntry {
  id: string;
  slug: string;
  title: string;
  moduleId: string;
  moduleSlug: string;
  moduleTitle: string;
  estimatedMinutes: number | null;
  dependsOn: string[];
  outcomes: Outcome[];
  quiz: Quiz | null;
  exercises: Exercise[];
  /** Id of the matching entry in the `lessons` content collection, if written. */
  contentEntryId: string | null;
  href: string;
}

export interface ModuleEntry {
  id: string;
  slug: string;
  title: string;
  rationale: string | null;
  cognitiveLoad: string | null;
  loadJustification: string | null;
  skillsUnlocked: string[];
  dependsOn: string[];
  estimatedMinutes: number | null;
  lessons: LessonEntry[];
}

export interface CourseEntry {
  slug: string;
  title: string;
  subtitle: string | null;
  language: string | null;
  status: string | null;
  created: string | null;
  updated: string | null;
  modules: ModuleEntry[];
  audience: Audience['learner_profile'] | null;
  project: Project | null;
  glossary: Glossary | null;
  lessonCount: number;
  totalMinutes: number;
  /** True when any artefact is marked `stale`, i.e. upstream changed after it was written. */
  hasStale: boolean;
  /** Non-fatal problems found while reading. Surfaced in the dev console. */
  warnings: string[];
  href: string;
}

/** Rejects anything that could escape `courses/` when joined onto a path. */
function isSafeSegment(value: string): boolean {
  return SLUG.test(value);
}

/** Resolves a course-relative path, refusing anything that lands outside `courses/`. */
function resolveInside(courseSlug: string, relative: string): string | null {
  const base = path.join(COURSES_DIR, courseSlug);
  const resolved = path.resolve(base, relative);
  const prefix = base + path.sep;
  return resolved === base || resolved.startsWith(prefix) ? resolved : null;
}

function readYaml<S extends z.ZodType>(
  absolutePath: string | null,
  schema: S,
  label: string,
  warnings: string[],
): z.infer<S> | null {
  if (!absolutePath) {
    warnings.push(`${label}: path escapes the courses directory, refusing to read it`);
    return null;
  }
  let raw: string;
  try {
    raw = fs.readFileSync(absolutePath, 'utf8');
  } catch {
    warnings.push(`${label}: file not found at ${path.relative(COURSES_DIR, absolutePath)}`);
    return null;
  }

  let data: unknown;
  try {
    data = parseYaml(raw);
  } catch (error) {
    warnings.push(`${label}: not valid YAML (${(error as Error).message})`);
    return null;
  }

  const parsed = schema.safeParse(data);
  if (!parsed.success) {
    const first = parsed.error.issues[0];
    const where = first?.path.join('.') || '(root)';
    warnings.push(`${label}: unexpected shape at ${where} (${first?.message})`);
    return null;
  }
  return parsed.data;
}

/** Course directories that actually carry a manifest. */
export function listCourseSlugs(): string[] {
  let entries: fs.Dirent[];
  try {
    entries = fs.readdirSync(COURSES_DIR, { withFileTypes: true });
  } catch {
    return [];
  }
  return entries
    .filter((entry) => entry.isDirectory() && isSafeSegment(entry.name))
    .filter((entry) => fs.existsSync(path.join(COURSES_DIR, entry.name, 'course.yaml')))
    .map((entry) => entry.name)
    .sort();
}

function loadCourse(slug: string): CourseEntry | null {
  const warnings: string[] = [];
  const manifest = readYaml(
    resolveInside(slug, 'course.yaml'),
    courseManifestSchema,
    `${slug}/course.yaml`,
    warnings,
  );
  if (!manifest) return null;

  const artefactPath = (name: string) => {
    const ref = manifest.artefacts[name];
    return isPresent(ref) ? resolveInside(slug, ref!.path) : null;
  };

  const readArtefact = <S extends z.ZodType>(name: string, schema: S): z.infer<S> | null => {
    const ref = manifest.artefacts[name];
    if (!isPresent(ref)) return null;
    return readYaml(artefactPath(name), schema, `${slug}/${ref!.path}`, warnings);
  };

  const curriculum = readArtefact('curriculum', curriculumSchema);
  const outcomes = readArtefact('outcomes', outcomesSchema);
  const audience = readArtefact('audience', audienceSchema);
  const project = readArtefact('project', projectSchema);
  const glossary = readArtefact('glossary', glossarySchema);

  const outcomesByLesson = new Map<string, Outcome[]>(
    (outcomes?.lessons ?? []).map((lesson) => [lesson.id, lesson.outcomes]),
  );
  const curriculumModules = new Map((curriculum?.modules ?? []).map((m) => [m.id, m]));

  let hasStale = Object.values(manifest.artefacts).some((ref) => ref.status === 'stale');

  const modules: ModuleEntry[] = manifest.modules.map((module) => {
    const planned = curriculumModules.get(module.id);
    const plannedLessons = new Map((planned?.lessons ?? []).map((l) => [l.id, l]));

    const lessons: LessonEntry[] = module.lessons.map((lesson) => {
      for (const ref of [lesson.content, lesson.quiz, lesson.exercises, lesson.plan]) {
        if (ref?.status === 'stale') hasStale = true;
      }

      const quiz = isPresent(lesson.quiz)
        ? readYaml(
            resolveInside(slug, lesson.quiz!.path),
            quizSchema,
            `${slug}/${lesson.quiz!.path}`,
            warnings,
          )
        : null;

      const exercises = isPresent(lesson.exercises)
        ? readYaml(
            resolveInside(slug, lesson.exercises!.path),
            exercisesSchema,
            `${slug}/${lesson.exercises!.path}`,
            warnings,
          )
        : null;

      const contentRef = lesson.content;
      let contentEntryId: string | null = null;
      if (isPresent(contentRef)) {
        const absolute = resolveInside(slug, contentRef!.path);
        if (absolute && fs.existsSync(absolute)) {
          contentEntryId = `${slug}/${contentRef!.path.replace(/\.md$/i, '')}`;
        } else {
          warnings.push(`${slug}/${lesson.id}: content marked written but ${contentRef!.path} is not on disk`);
        }
      }

      return {
        id: lesson.id,
        slug: lesson.slug,
        title: lesson.title,
        moduleId: module.id,
        moduleSlug: module.slug,
        moduleTitle: module.title,
        estimatedMinutes: plannedLessons.get(lesson.id)?.estimated_minutes ?? null,
        dependsOn: plannedLessons.get(lesson.id)?.depends_on ?? [],
        outcomes: outcomesByLesson.get(lesson.id) ?? [],
        quiz,
        exercises: exercises?.exercises ?? [],
        contentEntryId,
        href: `/courses/${slug}/${module.slug}/${lesson.slug}/`,
      };
    });

    return {
      id: module.id,
      slug: module.slug,
      title: module.title,
      rationale: planned?.rationale ?? null,
      cognitiveLoad: planned?.cognitive_load ?? null,
      loadJustification: planned?.load_justification ?? null,
      skillsUnlocked: planned?.skills_unlocked ?? [],
      dependsOn: planned?.depends_on ?? [],
      estimatedMinutes: planned?.estimated_minutes ?? null,
      lessons,
    };
  });

  const lessonCount = modules.reduce((total, module) => total + module.lessons.length, 0);
  const totalMinutes = modules.reduce((total, module) => total + (module.estimatedMinutes ?? 0), 0);

  return {
    slug,
    title: manifest.course.title,
    subtitle: manifest.course.subtitle ?? null,
    language: manifest.course.language ?? null,
    status: manifest.course.status ?? null,
    created: manifest.course.created ?? null,
    updated: manifest.course.updated ?? null,
    modules,
    audience: audience?.learner_profile ?? null,
    project,
    glossary,
    lessonCount,
    totalMinutes,
    hasStale,
    warnings,
    href: `/courses/${slug}/`,
  };
}

let cache: CourseEntry[] | null = null;

/**
 * Every readable course, in slug order.
 *
 * Memoised for a production build, where the tree cannot change mid-run. In dev
 * it is re-read on every call so that adding a course only needs a page reload,
 * which is what the Vite watcher plugin triggers.
 */
export function getAllCourses(): CourseEntry[] {
  if (import.meta.env.PROD && cache) return cache;

  const courses = listCourseSlugs()
    .map(loadCourse)
    .filter((course): course is CourseEntry => course !== null);

  for (const course of courses) {
    for (const warning of course.warnings) {
      console.warn(`[courses] ${warning}`);
    }
  }

  if (import.meta.env.PROD) cache = courses;
  return courses;
}

export function getCourse(slug: string): CourseEntry | undefined {
  return getAllCourses().find((course) => course.slug === slug);
}

/** Every lesson of a course flattened into module then lesson order. */
export function flattenLessons(course: CourseEntry): LessonEntry[] {
  return course.modules.flatMap((module) => module.lessons);
}

/** The lesson before and after `lessonId`, for the footer navigation. */
export function siblingLessons(
  course: CourseEntry,
  lessonId: string,
): { previous: LessonEntry | null; next: LessonEntry | null } {
  const lessons = flattenLessons(course);
  const index = lessons.findIndex((lesson) => lesson.id === lessonId);
  if (index === -1) return { previous: null, next: null };
  return {
    previous: lessons[index - 1] ?? null,
    next: lessons[index + 1] ?? null,
  };
}

/** Looks a lesson up by id, for resolving `first_used` and milestone references. */
export function findLesson(course: CourseEntry, lessonId: string): LessonEntry | undefined {
  return flattenLessons(course).find((lesson) => lesson.id === lessonId);
}

export function findModule(course: CourseEntry, moduleId: string): ModuleEntry | undefined {
  return course.modules.find((module) => module.id === moduleId);
}
