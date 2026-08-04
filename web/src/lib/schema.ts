import { z } from 'astro/zod';

/**
 * Schemas mirroring `.github/skills/course-state/SKILL.md`.
 *
 * They are deliberately lenient: every object is loose, and anything the viewer
 * does not render is left untyped. The authoring pipeline owns validation
 * (`validate.py`); this file only has to be able to *display* whatever is on
 * disk, including a course that is halfway through being generated.
 */

/** YAML may hand back a `Date` for an ISO date scalar; normalise to `YYYY-MM-DD`. */
const dateish = z.preprocess(
  (value) => (value instanceof Date ? value.toISOString().slice(0, 10) : value),
  z.string(),
);

/** `missing | current | stale` in practice, but an unknown value must not break a page. */
export const artefactStatusSchema = z.string();

export const artefactRefSchema = z.looseObject({
  path: z.string(),
  status: artefactStatusSchema.default('missing'),
});

/** True when an artefact has been generated and so is worth trying to read. */
export function isPresent(ref: { status: string } | undefined | null): boolean {
  return Boolean(ref) && ref!.status !== 'missing';
}

// ---------------------------------------------------------------- course.yaml

export const manifestLessonSchema = z.looseObject({
  id: z.string(),
  slug: z.string(),
  title: z.string(),
  plan: artefactRefSchema.optional(),
  content: artefactRefSchema.optional(),
  exercises: artefactRefSchema.optional(),
  quiz: artefactRefSchema.optional(),
});

export const manifestModuleSchema = z.looseObject({
  id: z.string(),
  slug: z.string(),
  title: z.string(),
  lessons: z.array(manifestLessonSchema).default([]),
});

export const courseManifestSchema = z.looseObject({
  schema_version: z.number().optional(),
  course: z.looseObject({
    slug: z.string(),
    title: z.string(),
    subtitle: z.string().nullish(),
    language: z.string().optional(),
    status: z.string().optional(),
    created: dateish.optional(),
    updated: dateish.optional(),
  }),
  artefacts: z.record(z.string(), artefactRefSchema).default({}),
  modules: z.array(manifestModuleSchema).default([]),
});

// -------------------------------------------------------------- audience.yaml

export const audienceSchema = z.looseObject({
  learner_profile: z.looseObject({
    experience: z.string().optional(),
    industry: z.string().optional(),
    language: z.string().optional(),
    time_available: z.string().optional(),
    motivation: z.array(z.string()).default([]),
    prerequisites: z
      .looseObject({
        assumed: z.array(z.string()).default([]),
        must_teach: z.array(z.string()).default([]),
      })
      .optional(),
    constraints: z.array(z.string()).default([]),
    common_misconceptions: z
      .array(
        z.looseObject({
          misconception: z.string(),
          correction: z.string(),
          address_in: z.string().nullish(),
        }),
      )
      .default([]),
  }),
});

// ------------------------------------------------------------ curriculum.yaml

export const curriculumSchema = z.looseObject({
  modules: z
    .array(
      z.looseObject({
        id: z.string(),
        title: z.string(),
        rationale: z.string().optional(),
        skills_unlocked: z.array(z.string()).default([]),
        depends_on: z.array(z.string()).default([]),
        estimated_minutes: z.number().optional(),
        cognitive_load: z.string().optional(),
        load_justification: z.string().optional(),
        lessons: z
          .array(
            z.looseObject({
              id: z.string(),
              title: z.string(),
              depends_on: z.array(z.string()).default([]),
              estimated_minutes: z.number().optional(),
            }),
          )
          .default([]),
      }),
    )
    .default([]),
});

// -------------------------------------------------------------- outcomes.yaml

export const outcomeSchema = z.looseObject({
  id: z.string(),
  statement: z.string(),
  bloom: z.string().optional(),
  evidence: z.string().optional(),
});

export const outcomesSchema = z.looseObject({
  lessons: z
    .array(
      z.looseObject({
        id: z.string(),
        outcomes: z.array(outcomeSchema).default([]),
      }),
    )
    .default([]),
});

// --------------------------------------------------------------- project.yaml

export const projectSchema = z.looseObject({
  project: z.looseObject({
    title: z.string(),
    brief: z.string().optional(),
    deliverables: z.array(z.string()).default([]),
    constraints: z.array(z.string()).default([]),
    estimated_minutes: z.number().optional(),
  }),
  milestones: z
    .array(
      z.looseObject({
        id: z.string(),
        after: z.string().optional(),
        title: z.string(),
        task: z.string().optional(),
        produces: z.string().optional(),
        marked_by: z.array(z.string()).default([]),
        estimated_minutes: z.number().optional(),
      }),
    )
    .default([]),
  rubric: z
    .array(
      z.looseObject({
        id: z.string(),
        criterion: z.string(),
        assesses_skill: z.string().optional(),
        module: z.string().optional(),
        levels: z
          .looseObject({
            not_yet: z.string().optional(),
            developing: z.string().optional(),
            proficient: z.string().optional(),
          })
          .optional(),
      }),
    )
    .default([]),
});

// -------------------------------------------------------------- glossary.yaml

export const glossarySchema = z.looseObject({
  terms: z
    .array(
      z.looseObject({
        term: z.string(),
        definition: z.string(),
        first_used: z.string().optional(),
        aliases: z.array(z.string()).default([]),
      }),
    )
    .default([]),
});

// ------------------------------------------------------------ <lesson>.quiz.yaml

export const quizItemSchema = z.looseObject({
  id: z.string(),
  assesses: z.string().optional(),
  bloom: z.string().optional(),
  kind: z.string(),
  prompt: z.string(),
  options: z
    .array(
      z.looseObject({
        text: z.string(),
        correct: z.boolean().default(false),
        why_wrong: z.string().optional(),
      }),
    )
    .optional(),
  success_criteria: z.string().optional(),
});

export const quizSchema = z.looseObject({
  lesson: z.string().optional(),
  items: z.array(quizItemSchema).default([]),
});

// ------------------------------------------------------- <lesson>.exercises.yaml

export const exerciseSchema = z.looseObject({
  id: z.string(),
  /** The outcome this practises. Named `exercises` by the pipeline schema. */
  exercises: z.string().optional(),
  kind: z.string().optional(),
  estimated_minutes: z.number().optional(),
  setup: z.string().optional(),
  task: z.string(),
  hints: z.array(z.string()).default([]),
  solution: z.string().optional(),
  success_criteria: z.string().optional(),
});

export const exercisesSchema = z.looseObject({
  lesson: z.string().optional(),
  exercises: z.array(exerciseSchema).default([]),
});

// ---------------------------------------------------------------------- types

export type CourseManifest = z.infer<typeof courseManifestSchema>;
export type ManifestModule = z.infer<typeof manifestModuleSchema>;
export type ManifestLesson = z.infer<typeof manifestLessonSchema>;
export type Audience = z.infer<typeof audienceSchema>;
export type Curriculum = z.infer<typeof curriculumSchema>;
export type CurriculumModule = Curriculum['modules'][number];
export type CurriculumLesson = CurriculumModule['lessons'][number];
export type Outcomes = z.infer<typeof outcomesSchema>;
export type Outcome = z.infer<typeof outcomeSchema>;
export type Project = z.infer<typeof projectSchema>;
export type Milestone = Project['milestones'][number];
export type RubricCriterion = Project['rubric'][number];
export type Glossary = z.infer<typeof glossarySchema>;
export type GlossaryTerm = Glossary['terms'][number];
export type Quiz = z.infer<typeof quizSchema>;
export type QuizItem = z.infer<typeof quizItemSchema>;
export type Exercises = z.infer<typeof exercisesSchema>;
export type Exercise = z.infer<typeof exerciseSchema>;
