/**
 * Splits a lesson's Markdown into the steps the viewer pages it over.
 *
 * The pipeline writes one long file per lesson, and it stays one long file: this
 * is a read-time view of it, so nothing under `courses/` has to change. A lesson
 * is cut at its top level (`##`) headings, which is the structure the lesson
 * planner already imposes, and the practice and quiz blocks become steps of
 * their own at the end.
 *
 * Cutting is fence-aware. A `##` inside a fenced code block is a comment in a
 * shell transcript, not a heading, and splitting there would leave an unclosed
 * fence on one page and an orphaned one on the next.
 */

const FENCE = /^(\s{0,3})(`{3,}|~{3,})/;
const HEADING = /^##\s+(.+?)\s*$/;
const H1 = /^#\s+(.+?)\s*$/;

export type LessonStepKind = 'content' | 'exercises' | 'quiz';

export interface LessonStep {
  /** Path segment for the step, or `null` for the first one, which keeps the lesson URL. */
  slug: string | null;
  /** Heading shown above the step body and in the step list. */
  label: string;
  kind: LessonStepKind;
  /** Markdown for a content step, minus its own heading. Empty for the others. */
  markdown: string;
  /** Text before the first heading — the outcome list. Only ever on the first step. */
  preamble: string;
}

interface Section {
  title: string;
  markdown: string;
}

function slugify(value: string): string {
  const slug = value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
  return slug || 'section';
}

/** Splits the body at top level headings, ignoring anything inside a code fence. */
function splitSections(body: string): { preamble: string; sections: Section[] } {
  const lines = body.split('\n');
  const sections: Section[] = [];
  const preamble: string[] = [];
  let current: { title: string; lines: string[] } | null = null;
  let fence: string | null = null;

  for (const line of lines) {
    const fenceMatch = FENCE.exec(line);
    if (fenceMatch) {
      const marker = fenceMatch[2]!;
      if (fence === null) fence = marker[0]!;
      else if (marker[0] === fence) fence = null;
    }

    const heading = fence === null ? HEADING.exec(line) : null;
    if (heading) {
      if (current) sections.push({ title: current.title, markdown: current.lines.join('\n').trim() });
      current = { title: heading[1]!, lines: [] };
      continue;
    }

    if (current) current.lines.push(line);
    else if (fence !== null || !H1.test(line)) preamble.push(line);
  }

  if (current) sections.push({ title: current.title, markdown: current.lines.join('\n').trim() });

  return { preamble: preamble.join('\n').trim(), sections };
}

export interface BuildStepsOptions {
  /** Raw lesson Markdown, or `null` when the lesson has not been written yet. */
  body: string | null;
  /** Lesson title, used when there is no content to cut up. */
  title: string;
  hasExercises: boolean;
  hasQuiz: boolean;
}

/**
 * The ordered steps of one lesson. Always at least one, so an unwritten lesson
 * still has a page that explains itself.
 */
export function buildLessonSteps({
  body,
  title,
  hasExercises,
  hasQuiz,
}: BuildStepsOptions): LessonStep[] {
  const { preamble, sections } = body ? splitSections(body) : { preamble: '', sections: [] };

  const steps: LessonStep[] = sections.map((section) => ({
    slug: slugify(section.title),
    label: section.title,
    kind: 'content' as const,
    markdown: section.markdown,
    preamble: '',
  }));

  if (steps.length === 0) {
    steps.push({ slug: null, label: title, kind: 'content', markdown: preamble, preamble: '' });
  } else {
    steps[0]!.preamble = preamble;
  }

  if (hasExercises) {
    steps.push({ slug: 'practice', label: 'Practice', kind: 'exercises', markdown: '', preamble: '' });
  }
  if (hasQuiz) {
    steps.push({
      slug: 'knowledge-check',
      label: 'Knowledge check',
      kind: 'quiz',
      markdown: '',
      preamble: '',
    });
  }

  // Two sections can share a heading, and a heading can collide with the
  // practice or quiz step. Every step needs a URL of its own.
  const seen = new Set<string>();
  for (const step of steps) {
    if (step.slug === null) continue;
    let candidate = step.slug;
    for (let n = 2; seen.has(candidate); n += 1) candidate = `${step.slug}-${n}`;
    seen.add(candidate);
    step.slug = candidate;
  }

  // The first step keeps the plain lesson URL, so existing links still land.
  steps[0]!.slug = null;
  return steps;
}

/** URL of one step, given the lesson's own href (which ends in a slash). */
export function stepHref(lessonHref: string, step: LessonStep): string {
  return step.slug ? `${lessonHref}${step.slug}/` : lessonHref;
}
