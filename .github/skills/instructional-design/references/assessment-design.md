# Assessment Design

Read this before writing `assessment.yaml`. It covers what each kind of assessment is for,
how to level an item, and the failure modes that make an assessment look rigorous while
testing nothing.

## Why assessment comes before the lesson

In backward design, evidence is step two and the route is step three. An assessment written
after the prose can only test what the prose happened to cover, which makes it impossible for
the assessment to reveal that the lesson missed its outcome — the two agree by construction.
Writing it first breaks that circularity: the lesson now has to satisfy a target it did not
choose.

The practical consequence is that a vague `evidence` field becomes visible here. If you
cannot turn "learner understands images" into something a person can be handed, the outcome
was never measurable and the outcomes stage needs to run again. Report it; do not paper over
it with a question you invented.

## The four kinds

| Kind | Runs | Answers |
|---|---|---|
| Diagnostic | Before the course | Was the audience profile right? |
| Formative | Inside a lesson | Is this outcome landing, now, while it can still be fixed? |
| Checkpoint | After a module | Did the module's lessons combine into a skill? |
| Summative | After the course | Can the learner do what the course claimed? |

### Diagnostic

The only assessment aimed at the course rather than the learner. Each item probes one entry
from `common_misconceptions` or `prerequisites.assumed` in `audience.yaml`, quoted verbatim
so the link cannot silently drift. The `reveals` field states what a wrong answer means for
the course: which lesson needs more time, which prerequisite has to be taught after all.

A diagnostic that probes something the audience profile never claimed is untethered — you
have no basis for the expected answer, and nothing changes whatever the learner says.

### Formative

At least one per outcome. This is the load-bearing kind: it is what makes an outcome a
commitment rather than a claim.

Match `kind` to the cognitive work rather than to convenience:

| Bloom level | Fits | Does not fit |
|---|---|---|
| `remember`, `understand` | `question` | — |
| `apply` | `task` | a question about how you would do it |
| `analyze` | `prediction`, `comparison` | recall of the parts being analysed |
| `evaluate` | `scenario` with a real trade-off | a scenario where one option wins on everything |
| `create` | `task` producing an artefact | a task with one correct answer |

The most common defect is an `analyze` outcome assessed by a recall question. It passes the
id checks and the level check, and it tests nothing the outcome claimed.

### Checkpoint

One per module, drawing only on that module's outcomes. A checkpoint that any single lesson
could have answered alone is a formative item in the wrong place. Prefer items that require
two lessons combined — that combination is what the module claimed to build.

### Summative

Covers at least one outcome from every module, at the highest level the course legitimately
reaches. A summative pitched above the course's own ceiling fails learners for something they
were never taught; one pitched at `remember` for an `apply` course certifies nothing.

## Levelling an item

An item may sit at or below the level of the outcome it assesses, never above.

Assessing lower is legitimate as a scaffold: a recall check before an `analyze` item confirms
the learner has the parts before being asked to relate them. Assessing higher is not a
stretch goal, it is a broken contract — the course promised one thing and marked another.

When an item feels harder than its outcome, one of the two is wrong. Decide which. Usually
the outcome was underclaimed and the outcomes stage should be re-run, not the item watered
down.

## Writing success criteria

`success_criteria` states what a correct response contains, specifically enough that a second
person marking the same response would reach the same verdict.

| Not a criterion | A criterion |
|---|---|
| The learner understands namespaces | Names namespaces as controlling what a process can see, and cgroups as capping what it can consume |
| Correctly compares the images | Chooses the smaller image and names at least one cost of doing so |
| Demonstrates good judgement | Picks either option and justifies it against the stated constraint |

Note the third: where the item has a genuine trade-off, the criterion marks the reasoning,
not the choice. If only one answer can be right, it was not an `evaluate` item.

## Exercises and quizzes

`assessment.yaml` is the design: what evidence proves each outcome. Exercises and quizzes are
the instruments the learner actually receives, one pair per lesson.

| | `<lesson>.exercises.yaml` | `<lesson>.quiz.yaml` |
|---|---|---|
| Done | after the lesson, with it closed | after the lesson, from memory |
| Covers | every outcome at `apply` or above | every outcome |
| Produces | a thing the learner made or worked out | a markable answer |
| Feedback | progressive hints, then a worked solution | `why_wrong` on each distractor |

The split matters because they fail differently. An exercise fails by being a transcript —
the learner types the commands and learns nothing. A quiz fails by being answerable without
the lesson, either from general knowledge or from the shape of the options.

### Exercises are not the lesson's practice sections

The `guided_practice` and `independent_practice` sections inside `<lesson>.md` are worked
with the lesson open and the answer a paragraph away. That is the right design for a first
attempt and the wrong one for evidence.

An exercise carries its own `setup` because the learner no longer has the lesson in front of
them. Its task names a goal rather than a procedure: "establish whether the container's
process is the same process the host sees" can be got wrong, whereas "run `ps` in both and
compare" cannot — it has already been answered.

Hints exist so the learner can get unstuck without being given the answer. Order them from
where to look to what to compare, and check that someone who has read every hint still has
something left to do. If the last hint is the solution, you have written a walkthrough.

### Distractors carry the weight

Writing three plausible wrong answers is harder than writing the right one, and it is where a
multiple-choice item is won or lost. Every distractor should be a belief someone could
actually hold — which is why the schema requires `why_wrong` on each one. If you cannot say
why a learner would pick it, nobody will, and the item is a two-option question in disguise.

The best source of distractors is `audience.yaml`'s `common_misconceptions`, followed by the
wrong turns the lesson explicitly corrects. Both are already documented, both are known to be
live in this audience, and an item built from one tells you something specific when it is
missed.

Watch for items answerable by test-taking skill rather than knowledge: the longest option,
the only one that agrees grammatically with the prompt, the only one hedged with "usually".

## Failure modes


- **Answerable without the lesson.** If general knowledge or common sense gets it right, the
  item measures the intake, not the teaching.
- **The prompt contains the answer.** Usually from writing the criterion first and then
  padding it into a question.
- **Reworded duplicates.** Two items for one outcome that differ only in phrasing give one
  item's worth of evidence and twice the marking.
- **Unassessed outcome.** The course claims something it never has to make good on. The
  validator fails this, but it is worth seeing why it is fatal rather than untidy.
- **Assessment as recap.** An item whose answer is the last paragraph of the lesson tests
  short-term memory of the prose.
