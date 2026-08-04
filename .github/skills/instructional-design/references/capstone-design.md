# Capstone Design

A capstone is not a longer exercise. Exercises and quizzes test outcomes one at a time,
which is what makes them markable and what makes them incomplete: a learner can pass every
item in a course and still be unable to do the job, because the job requires holding several
skills at once under a constraint that decides between them.

The capstone is the only artefact that tests integration. Its rubric therefore maps to
`skills_unlocked` in `curriculum.yaml` — module-level skills — rather than to the per-lesson
outcomes everything else is built from. If a criterion can be satisfied by one lesson's
outcome alone, it belongs in that lesson's exercises.

## The two-way mapping

Every rubric criterion names a skill from some module's `skills_unlocked`, verbatim. Both
directions are checked, and both catch a different failure:

| Direction | Failure it catches |
|---|---|
| Criterion with no matching skill | The project drifted; it marks something the course never taught |
| Skill with no criterion | The course claims a skill the capstone never asks for |

The second is the one that matters. A module whose skill no criterion touches is a module
the capstone does not need, and that is worth knowing before a learner spends the time. The
usual resolution is not to invent a criterion — it is to ask whether the module earns its
place.

## Milestones

One per module, placed after it, in module order. A capstone delivered whole at the end is a
capstone the learner starts the night before, and it gives the course no chance to catch a
misunderstanding while it is still cheap to fix.

Each milestone cites the rubric criteria its deliverable can first be judged against. This
is what enforces the ordering that matters: a milestone after module `m01` may only cite
criteria whose skill belongs to `m01` or earlier. Citing a later module's skill means the
milestone asks for something not yet taught, which reads to the learner as the course being
badly sequenced, and is usually a sign the capstone was designed backwards from the finished
artefact rather than forwards from the modules.

## Levels

Three: `not_yet`, `developing`, `proficient`. Each states what the *work* contains, not how
good it is. The test is whether a second marker, given only the level descriptions and the
learner's submission, would land on the same level.

| Not a level | Why |
|---|---|
| "Explains the model well" | "Well" is the marker's opinion, not a property of the work |
| "Correctly identifies the layers" | Says the answer is right without saying what right looks like |
| "Shows a good understanding" | Nothing in the submission corresponds to this |
| "Does not do the above" | Defines the level by absence; gives a learner nothing to aim at |

A level written as evidence reads: "Names the layer carrying the largest share and the build
step that produced it." A marker can find that or not find it. `developing` is the hardest of
the three and the one most often written as a hedge — it should describe the partial work
that is actually common, not "somewhere between the other two".

## Time

The capstone sits outside the taught-time budget, like exercises: `time_available` in
`audience.yaml` is time in lessons, and the capstone is done with the course closed. It is
still bounded. A capstone longer than the course that prepares it is not integrating what
was taught, it is teaching something new, and it should be a module.

## Failure modes

| Symptom | What went wrong |
|---|---|
| Rubric criteria restate the lesson outcomes | It is an exam in project clothing; nothing integrates |
| One milestone, at the end | No checkpoint while a misunderstanding is still cheap |
| A criterion no milestone cites | Marked but never built toward |
| Levels differ only by an adverb | Not a scale; the marker is guessing |
| Brief specifies the solution | The learner executes a plan instead of making the decisions being marked |
| Constraints contradict `audience.yaml` | The capstone assumes tooling the audience said it does not have |
