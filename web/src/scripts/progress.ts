/**
 * Learner progress, kept in `localStorage`.
 *
 * Nothing here is authoritative — it is a convenience for one browser on one
 * machine. Every access is guarded, because storage can be unavailable (private
 * browsing, quota, a blocked origin) and a viewer that cannot remember a tick is
 * far better than a viewer that fails to render.
 */

const KEY = 'st-course-progress/v1';

export interface QuizScore {
  correct: number;
  total: number;
}

export interface LessonProgress {
  completed?: boolean;
  quiz?: QuizScore;
  updated?: string;
}

export type CourseProgress = Record<string, LessonProgress>;
export type ProgressStore = Record<string, CourseProgress>;

export const PROGRESS_EVENT = 'st-progress:changed';

function read(): ProgressStore {
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return {};
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return {};
    return parsed as ProgressStore;
  } catch {
    return {};
  }
}

function write(store: ProgressStore): void {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(store));
  } catch {
    // Storage unavailable or full. The page keeps working without persistence.
    return;
  }
}

function announce(courseSlug: string): void {
  window.dispatchEvent(new CustomEvent(PROGRESS_EVENT, { detail: { courseSlug } }));
}

function update(courseSlug: string, lessonId: string, patch: LessonProgress): void {
  const store = read();
  const course = store[courseSlug] ?? {};
  course[lessonId] = { ...course[lessonId], ...patch, updated: new Date().toISOString() };
  store[courseSlug] = course;
  write(store);
  announce(courseSlug);
}

export function getCourseProgress(courseSlug: string): CourseProgress {
  return read()[courseSlug] ?? {};
}

export function getLessonProgress(courseSlug: string, lessonId: string): LessonProgress {
  return getCourseProgress(courseSlug)[lessonId] ?? {};
}

export function isComplete(courseSlug: string, lessonId: string): boolean {
  return getLessonProgress(courseSlug, lessonId).completed === true;
}

export function setComplete(courseSlug: string, lessonId: string, completed: boolean): void {
  update(courseSlug, lessonId, { completed });
}

export function recordQuizScore(courseSlug: string, lessonId: string, score: QuizScore): void {
  update(courseSlug, lessonId, { quiz: score });
}

export function countCompleted(courseSlug: string, lessonIds: string[]): number {
  const course = getCourseProgress(courseSlug);
  return lessonIds.filter((id) => course[id]?.completed === true).length;
}

export function resetCourse(courseSlug: string): void {
  const store = read();
  delete store[courseSlug];
  write(store);
  announce(courseSlug);
}

/** Runs `handler` now and again whenever progress for any course changes. */
export function onProgressChange(handler: () => void): void {
  handler();
  window.addEventListener(PROGRESS_EVENT, handler);
  // Keep two tabs of the same course in step.
  window.addEventListener('storage', (event) => {
    if (event.key === KEY) handler();
  });
}
