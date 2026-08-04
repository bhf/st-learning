# Backward Design

Design from the destination backwards. Content is chosen last, not first.

## The three stages

**Stage 1 — Identify the desired results.** What must the learner be able to do afterwards?
Constrain it by what is worth the time you have. This produces the module list and the
`skills_unlocked` on each module.

**Stage 2 — Determine acceptable evidence.** How would you know they can do it? Write the
evidence before writing any content. This produces the `evidence` field on every outcome,
and in Phase 2 it becomes the assessment.

**Stage 3 — Plan the learning experience.** Only now choose lessons, sections, examples, and
activities, each justified by the outcome it serves.

The order matters because stages 1 and 2 constrain stage 3. Reverse them and you get
content in search of a justification.

## How it maps to the artefacts

| Stage | Artefact | Agent |
|---|---|---|
| Prerequisite | `audience.yaml` | audience-analyst |
| 1 | `curriculum.yaml` | curriculum-designer |
| 2 | `outcomes.yaml`, specifically `evidence` | outcomes-designer |
| 3 | `*.plan.yaml` then `*.md` | lesson-planner, lesson-writer |

The stage dependency order in the `course-state` skill is backward design made mechanical.
An agent refusing to run because its upstream artefact is missing is the method being
enforced, not an inconvenience to route around.

## Audience first

Backward design assumes you know who is arriving. `audience.yaml` comes before stage 1
because the same destination produces a different course for different starting points.

Three fields do most of the work:

- `prerequisites.assumed` bounds where the course starts.
- `prerequisites.must_teach` is a commitment. Anything listed must be covered by a lesson.
- `common_misconceptions` are wrong models already in the learner's head. Each one needs a
  lesson assigned in `address_in`, because a misconception left standing quietly corrupts
  everything built on top of it.

## Relationship to ADDIE

ADDIE describes the project lifecycle. Backward design describes how to design the content.
They are complementary, not alternatives.

| ADDIE phase | Where it lives here |
|---|---|
| Analysis | `audience.yaml` |
| Design | `curriculum.yaml`, `outcomes.yaml` |
| Development | `*.plan.yaml`, `*.md` |
| Implementation | Phase 4 export and delivery |
| Evaluation | Phase 3 reviewers, Phase 5 learning analytics |

## Alignment

Every element must trace to an outcome, and every outcome must be reachable from the
content. Two checks catch most misalignment, and both are enforced by the validator:

- Every outcome is covered by at least one plan section.
- Every plan section covers at least one outcome, except `introduction`, `summary`, and
  `next_lesson`.

A section covering no outcome is content that survived from an earlier draft. Either find
the outcome it serves or cut it.

## Applying it to a revision

When regenerating part of an existing course, re-enter at the earliest stage the change
affects, not at the content.

- The audience was wrong → everything downstream is stale. Start again at stage 1.
- A module is in the wrong place → stage 1, then let outcomes and plans follow.
- An outcome is unmeasurable → stage 2, then replan the lesson.
- The prose is weak but the plan is sound → stage 3 only. Rewrite the content.

The artefact status cascade encodes exactly this. Trust it rather than patching downstream
files by hand.
