# Bloom's Taxonomy

Six levels, lowest to highest. Each level assumes the ones below it.

The tables here are generated from [bloom-verbs.yaml](../assets/bloom-verbs.yaml), which the
validator reads directly. If you add a verb, add it to the data file and mirror it here.

| Level | The learner can | Typical evidence |
|---|---|---|
| `remember` | Retrieve a fact without transforming it | Names, lists, or labels something correctly |
| `understand` | Explain an idea in their own terms | Paraphrases without copying the wording used in the lesson |
| `apply` | Use a procedure in a new but familiar situation | Produces a correct result on an unseen instance |
| `analyze` | Break something into parts and relate them | Attributes an effect to the right cause |
| `evaluate` | Judge against criteria and defend the judgement | Recommends an option and names the trade-off accepted |
| `create` | Assemble parts into something new | Produces a working artefact that did not exist before |

## Verbs by level

A verb may appear at more than one level. `select` is `remember` when the learner picks a
definition from a list, and `apply` when they choose a tool for a stated constraint. The
validator accepts any level that lists the verb, so the level you declare must match the
cognitive work the lesson actually demands.

**remember** — define, identify, label, list, match, name, outline, recall, recognise,
recognize, repeat, select, state

**understand** — classify, compare, describe, exemplify, explain, illustrate, infer,
interpret, paraphrase, restate, summarise, summarize, translate

**apply** — apply, calculate, configure, demonstrate, execute, implement, modify, predict,
produce, select, solve, use

**analyze** — analyse, analyze, attribute, compare, contrast, deconstruct, diagnose,
differentiate, distinguish, examine, organise, organize, trace

**evaluate** — appraise, argue, assess, critique, defend, evaluate, judge, justify,
prioritise, prioritize, recommend, validate, weigh

**create** — assemble, author, compose, construct, create, design, devise, formulate,
generate, plan, prototype, synthesise, synthesize

Both `-ise` and `-ize` spellings are accepted.

## Banned verbs

Never open an outcome with these. They name an internal state that cannot be observed, so
the outcome cannot be assessed.

appreciate, believe, comprehend, grasp, know, learn, realise, realize, understand

The fix is to state the observable consequence instead:

| Instead of | Write |
|---|---|
| Understand how containers isolate processes | Explain how a container restricts what a process can see |
| Know the three selection criteria | List the three selection criteria |
| Appreciate why sequencing matters | Justify the order of two modules against learner prerequisites |

Note that `understand` is banned as a *verb* while `understand` remains valid as a *level*.
An outcome at the `understand` level opens with `explain`, `describe`, or `summarise`.

## Choosing a level

Ask what the learner must produce, then match it:

- Recites it back → `remember`
- Puts it in their own words → `understand`
- Does it on a new example → `apply`
- Explains why something behaved as it did → `analyze`
- Chooses between options and defends the choice → `evaluate`
- Builds something → `create`

If two levels seem to fit, choose the lower one. Overclaiming is the more common error, and
it produces assessments the lesson never prepared anyone for.

## Progression

Level should trend upward across a module. Regression is a signal, not automatically a
fault: a lesson opening a new topic legitimately returns to `remember`.

```text
m01-l01   remember -> understand -> analyze
m01-l02   understand -> apply -> analyze
m02-l01   apply -> analyze -> evaluate
```

That shape is healthy. The ceiling rises lesson by lesson, and each lesson still starts low
enough to bring everyone in.

## Common mistakes

**Two verbs in one outcome.** "Explain and apply the layer model" is two outcomes at two
levels. Split it.

**A verb that does not match the evidence.** An outcome saying `evaluate` whose evidence is
"learner lists the three criteria" is actually `remember`. Fix whichever is wrong.

**Levelling by topic difficulty.** A hard topic explained is still `understand`. The level
describes the cognitive operation, not the subject matter.

**Outcomes that describe the lesson.** "This lesson covers image layers" is not an outcome.
Outcomes describe the learner.
