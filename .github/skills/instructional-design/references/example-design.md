# Example Design

An example is not decoration on top of an explanation. For anything at `apply` or above it
is the part that does the teaching: learners who read a rule and then a worked case
outperform learners who read the rule and then attempt the task themselves. The effect is
strongest for novices and weakens as expertise grows, which is why a beginner course should
be example-heavy and an advanced one should not.

This is also the stage where a lesson most easily fools its author. An example that restates
the definition in a code block feels like demonstration and teaches nothing. Typing examples
is how the pipeline tells those apart, because a type carries obligations a restatement
cannot meet.

## The five kinds

| Kind | Shows | Required fields |
|---|---|---|
| `worked` | Every step of a complete solution, with the reason for each | `steps` (≥3) |
| `completion` | A partially solved case the learner finishes | `steps` (≥3), `learner_completes` |
| `contrasting` | Two or more cases differing in one dimension | `cases` (≥2), `varies` |
| `non_example` | A case that looks like it qualifies but does not | `why_not` |
| `analogy` | A mapping onto knowledge the learner already has | `maps_to`, `breaks_down_at` |

Every example, whatever its kind, carries `id`, `kind`, `title`, `demonstrates`, and
`covers_outcomes`.

### `worked`

The default. Show the whole solution and, for each step, why that step and not another. The
reasoning is the payload — a transcript with no commentary is a log, not a worked example.

Fade them across a module. Full worked examples early, `completion` in the middle,
independent practice late. Holding learners on full worked examples after they no longer
need them slows them down; this is the expertise reversal effect, and it is the reason
`completion` exists as a separate kind rather than as a weaker `worked`.

### `completion`

A worked example with the last steps removed. `learner_completes` names exactly which steps
those are. It is the bridge between reading a solution and producing one, and it costs the
learner far less working memory than a blank page.

If `learner_completes` is "the whole thing", it is not a completion example. It is an
exercise, and it belongs in `<lesson>.exercises.yaml`.

### `contrasting`

Two cases that differ in exactly one dimension, named in `varies`. Learners cannot see what
a feature does until they have seen the case where it is absent. A single case leaves them
unable to tell which of its many properties mattered.

The discipline is holding everything else constant. If your two cases differ in three ways,
the learner cannot attribute the difference, and you have written two worked examples.

### `non_example`

A case that has the surface features but fails the definition, with `why_not` stating which
condition it misses. Concepts are learned as boundaries, and a learner shown only positive
cases will over-generalise. This is the kind most often skipped and the one that prevents
the most downstream confusion.

### `analogy`

Maps the new concept onto something in the audience's `prerequisites.assumed`. Cheap to
understand and dangerous to leave unbounded, so `breaks_down_at` is mandatory: an analogy
without stated limits is a misconception with a friendly face. Most of the misconceptions in
`audience.yaml` started life as an analogy nobody closed.

An analogy demonstrates nothing procedural. A lesson whose only example is an analogy has
explained what the thing is like and never shown the thing.

## Choosing kinds

| Outcome level | Reach for |
|---|---|
| `remember`, `understand` | `analogy`, `non_example`, `contrasting` |
| `apply` | `worked`, then `completion` |
| `analyze` | `contrasting`, `non_example` |
| `evaluate`, `create` | `contrasting` across whole solutions, `worked` for the judgement itself |

Any outcome at `apply` or above needs at least one `worked` or `completion` example in the
lesson. The others explain, compare, and bound the concept; only these two show the learner
how the thing is done.

## What counts as trivial

A trivial example is one whose removal would cost the lesson nothing. The reliable tests:

- It demonstrates only what the preceding paragraph already stated in words.
- Its `demonstrates` field could be pasted onto any example in the course.
- It has one step, or two. A procedure with a single step is a definition with a colon.
- It is an analogy, and it is the only example in the lesson.

`demonstrates` is the field that catches these. Write it as what the example shows *that the
theory section could not*. If nothing goes in that slot, the example is decoration.

## Failure modes

| Symptom | What went wrong |
|---|---|
| Every example is `worked` | No boundaries drawn; learners will over-generalise |
| Contrasting cases differ in several ways | Nothing is attributable; write worked examples instead |
| Analogy with no `breaks_down_at` | Manufacturing the next module's misconception |
| Example section has no examples | The section is theory wearing an example label |
| A `completion` example's answer appears in a later example | The withholding is decorative; the learner reads on and never commits |
| Steps read as finished prose | The planner is writing the lesson; steps are labels, not paragraphs |
| Same example carried through every section | One context, so learners bind the skill to it and cannot transfer |
