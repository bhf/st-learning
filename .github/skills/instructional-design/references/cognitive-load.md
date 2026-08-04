# Cognitive Load and Pacing

Working memory holds very little at once. Every design decision either respects that or
fights it. This is the reference behind the `cognitive_load`, `load_justification`, and
`estimated_minutes` fields in `curriculum.yaml`.

## Three kinds of load

| Kind | Source | What to do |
|---|---|---|
| Intrinsic | The inherent difficulty of the material | Cannot be removed. Sequence and chunk it |
| Extraneous | How the material is presented | Remove it. This is where most bad courses lose people |
| Germane | Effort spent building a mental model | Protect it. This is the learning |

The goal is not minimum load. It is spending the learner's limited capacity on germane load
instead of extraneous load.

Common sources of extraneous load, all of which are design faults:

- Terminology introduced before it is needed
- Examples that carry unrelated complexity
- Switching between two explanations of the same thing
- Forward references to material not yet taught
- Tooling setup in the middle of a conceptual lesson

## Rating a module

Count what is genuinely new in the module:

- New mental models (the expensive one)
- New terms
- New tools or environments
- New syntax

| Rating | Roughly | Terminology cap |
|---|---|---|
| `low` | One mental model, few new terms, no new tooling | 6 |
| `medium` | Two mental models, or one plus new tooling or syntax | 10 |
| `high` | Three or more mental models, or a new model plus new tooling plus new syntax | 15 |

The rating is a budget, set before any lesson is planned, because module sequencing depends
on it. The cap is what it commits the module to. The validator sums `terminology_introduced`
across the module's plans and enforces it once every lesson in the module is planned.

When the count exceeds the cap, one of two things is true, and they need different fixes:

- **The plans overshot.** Cut terms, or move one to a later module. No cascade.
- **The budget was wrong.** The module genuinely carries more than the rating admits. Fix
  `curriculum.yaml` and accept that everything downstream goes `stale`.

Raising the rating to clear the failure without deciding which of those it is defeats the
point. The rating feeds the sequencing rule below, so an inflated rating moves a real
constraint.

`load_justification` must name the specific sources, not restate the rating. "High because
it is difficult" is not a justification. "Three new mental models plus an unfamiliar CLI"
is. Do not state a term count in it — at the time it is written the lessons do not exist,
and the real count is derived from the plans instead.

## Sequencing rules

1. **One new mental model at a time.** Two competing models in one lesson means neither
   lands.
2. **Correct misconceptions before building on them.** A wrong model already in the
   learner's head consumes capacity every time it conflicts with the new material.
3. **Never place two `high` modules together.** Separate them with consolidation, or
   resequence.
4. **Introduce terminology at the point of use.** A glossary dump at the start is
   extraneous load with no anchor to attach to.
5. **Tooling and concepts are separate lessons** where possible. Debugging an environment
   while learning a model spends all capacity on the environment.

## Pacing

Estimate bottom-up. Section minutes sum to the lesson, lesson minutes sum to the module,
and module minutes sum to the course. Estimating a lesson total and dividing it hides
overloaded sections, and the validator will not catch what you never wrote down.

Rough section budgets for a 30 minute lesson:

| Section | Share |
|---|---|
| introduction, summary, next_lesson | 5 minutes total |
| motivation | 2 to 4 minutes |
| theory | 8 to 10 minutes |
| example | 5 to 7 minutes |
| practice, guided and independent | 8 to 10 minutes |

Practice should get at least as much time as theory. When theory dominates, learners
recognise the material later without being able to use it.

The course total must land within 15% of the learner's stated time budget. When it does
not, cut scope. Compressing every lesson equally keeps the same content and removes the
practice, which is the part that produces the learning.

## Spacing and retrieval

- A lesson after a gap needs an explicit reconnection to the previous one. That is what
  `references_previous` is for, and the content rules require it to appear in the prose.
- Recall beats rereading. A guided practice section that asks a question before giving the
  answer is worth more than a longer explanation.
- Revisit a mental model at least once in a later lesson. A model taught once and never
  used again does not survive the week.

## Signals a lesson is overloaded

- More than five outcomes
- More than five new terms in `terminology_introduced`
- A theory section over 12 minutes
- A section covering four or more outcomes
- The plan needs a new mental model explained before the motivation section makes sense

Any two of these together mean the lesson should be split.
