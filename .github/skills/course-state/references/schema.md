# Course State Schemas

`schema_version: 1`. Every YAML artefact carries this key at the top level.

Conventions used below: `?` marks an optional field. All dates are ISO 8601 (`YYYY-MM-DD`).
Enum values are exhaustive — do not invent new ones.

---

## `course.yaml`

The manifest. Read it before any write; update it after every write.

```yaml
schema_version: 1

course:
  slug: intro-to-kubernetes # string, matches folder name
  title: Introduction to Kubernetes # string
  subtitle: ? # string
  language: en # BCP 47 tag
  status: draft # draft | planned | authored
  created: 2026-08-01
  updated: 2026-08-01

artefacts:
  audience: { path: audience.yaml, status: current }
  curriculum: { path: curriculum.yaml, status: current }
  outcomes: { path: outcomes.yaml, status: stale }
  assessment: { path: assessment.yaml, status: missing }
  project: { path: project.yaml, status: missing }
  glossary: { path: glossary.yaml, status: missing }

modules:
  - id: m01
    slug: foundations
    title: Foundations
    lessons:
      - id: m01-l01
        slug: what-is-a-container
        title: What is a container?
        plan: { path: modules/m01-foundations/l01-what-is-a-container.plan.yaml, status: current }
        content: { path: modules/m01-foundations/l01-what-is-a-container.md, status: missing }
        exercises: { path: modules/m01-foundations/l01-what-is-a-container.exercises.yaml, status: missing }
        quiz: { path: modules/m01-foundations/l01-what-is-a-container.quiz.yaml, status: missing }
```

| Field | Type | Notes |
|---|---|---|
| `course.status` | enum | `draft` before curriculum, `planned` once all plans are current, `authored` once all content is current |
| `artefacts.<name>.status` | enum | `missing` \| `current` \| `stale` |
| `modules[].lessons[].plan` | object | `{ path, status }` — same status enum |
| `modules[].lessons[].content` | object | `{ path, status }` |
| `modules[].lessons[].exercises` | object | `{ path, status }` |
| `modules[].lessons[].quiz` | object | `{ path, status }` |

`modules` is ordered. Position in the list is the teaching order.

---

## `audience.yaml`

Written by the audience analyst. No upstream dependency.

```yaml
schema_version: 1

learner_profile:
  experience: beginner # beginner | intermediate | advanced
  industry: healthcare IT # string, or "general"
  language: en
  time_available: "6 hours total, 30 minute sessions"
  motivation:
    - Ship a service without waiting on the ops team
  prerequisites:
    assumed:
      - Comfortable with a Linux shell
    must_teach:
      - YAML syntax
  constraints:
    - No cloud account available during the course
    - Corporate proxy blocks public registries
  common_misconceptions:
    - misconception: A container is a lightweight virtual machine
      correction: Containers share the host kernel; there is no guest OS
      address_in: m01-l01 # lesson id, or null if not yet assigned
```

Rules:
- At least three `common_misconceptions`.
- `prerequisites.assumed` and `prerequisites.must_teach` are disjoint. A skill in
  `must_teach` must be covered by a lesson.
- `time_available`, `industry`, and `language` come from the user. Do not invent them.
- `address_in` is `null` until the curriculum exists, then backfilled by the curriculum designer.
  That backfill is the one permitted cross-stage edit and does not make `audience` stale.

---

## `curriculum.yaml`

Written by the curriculum designer. Upstream: `audience.yaml`.

```yaml
schema_version: 1

modules:
  - id: m01
    title: Foundations
    rationale: >
      Learners hold the "container = VM" misconception, so the mental model must be
      corrected before any tooling is introduced.
    skills_unlocked:
      - Explain the container isolation model
    depends_on: [] # module ids
    estimated_minutes: 90
    cognitive_load: low # low | medium | high
    load_justification: >
      One new mental model, no tooling, no syntax.
    lessons:
      - id: m01-l01
        title: What is a container?
        depends_on: [] # lesson ids
        estimated_minutes: 30
```

Rules:
- `rationale` explains *why this position in the sequence*, not what the module contains.
- `depends_on` is acyclic and may only reference earlier entries.
- Σ `lessons[].estimated_minutes` equals the module's `estimated_minutes`.
- Σ module `estimated_minutes` is within ±15% of `learner_profile.time_available`.
- `cognitive_load: high` requires a `load_justification` naming the specific load sources.
- `cognitive_load` is a **budget**, not a description. It is set here, before any lesson is
  planned, because module sequencing depends on it. It caps how much new terminology the
  module may introduce: `low` 6, `medium` 10, `high` 15.
- The actual count is derived from the lesson plans' `terminology_introduced` and checked
  against that cap. It is never stored, so it cannot drift. Exceeding the cap means either
  the plans overshot or the budget was wrong — decide which, do not adjust the rating to
  make the failure go away.
- Lesson ids and titles here must match `course.yaml` exactly.

---

## `outcomes.yaml`

Written by the outcomes designer. Upstream: `curriculum.yaml`.

```yaml
schema_version: 1

lessons:
  - id: m01-l01
    outcomes:
      - id: m01-l01-o1
        statement: "Explain how a container isolates a process from the host"
        bloom: understand # remember|understand|apply|analyze|evaluate|create
        evidence: "Learner describes namespaces and cgroups in their own words"
```

Rules:
- 3–5 outcomes per lesson.
- `statement` starts with exactly one observable verb and describes learner behaviour.
- Banned verbs: `understand`, `know`, `learn`, `be aware of`, `appreciate`, `be familiar with`.
- `bloom` must match the verb's level. Both the verb list and the banned list come from
  `instructional-design/assets/bloom-verbs.yaml`, and the validator enforces them. A verb
  valid at several levels is accepted at any of them.
- `evidence` states how the outcome would be observed. It is what the assessment designer
  builds each formative item from.
- Bloom level must not regress within a module unless the lesson introduces a new topic.

---

## `assessment.yaml`

Written by the assessment designer. Upstream: `outcomes.yaml`. Downstream: every lesson plan.

Assessment is designed **before** lesson planning, not after writing. You decide what
evidence would prove an outcome, then the lesson is built to produce that evidence. A quiz
written after the prose tests what happened to get written; an assessment written before it
tests what the outcome claimed.

```yaml
schema_version: 1

diagnostic:
  items:
    - id: dg1
      prompt: "In one sentence: what does a container share with the machine it runs on?"
      probes: misconception # misconception | prerequisite
      target: A container is a lightweight virtual machine
      reveals: >
        An answer naming a guest OS shows the VM model is still in place, and m01-l01
        needs to spend its full motivation section on it.

formative:
  - id: m01-l01-a1
    assesses: m01-l01-o1 # outcome id
    bloom: understand # must not exceed the outcome's level
    kind: question # question | task | prediction | comparison | scenario
    prompt: "Name the two kernel features that isolate a container, and what each one limits."
    success_criteria: "Names namespaces for visibility and cgroups for resource limits."

checkpoints:
  - id: cp-m01
    after: m01 # module id
    assesses: [m01-l01-o3, m01-l02-o3]
    prompt: "..."
    success_criteria: "..."

summative:
  id: sm
  assesses: [m01-l01-o3, m01-l02-o3, m02-l01-o3]
  prompt: "..."
  success_criteria: "..."
```

Id rules:

| Kind | Id form | Example |
|---|---|---|
| diagnostic item | `dg<N>` | `dg1` |
| formative item | `<lesson-id>-a<N>` | `m01-l01-a1` |
| checkpoint | `cp-<module-id>` | `cp-m01` |
| summative | `sm` | `sm` |

Rules:
- Every outcome in `outcomes.yaml` has **at least one** formative item. An outcome nothing
  assesses is a claim the course never tests.
- `bloom` must not exceed the level of the outcome it assesses. You may assess lower — a
  recall check on an `analyze` outcome is a legitimate scaffold — but assessing higher tests
  something the lesson never promised to teach.
- A formative item's id prefix names the lesson that owns the outcome it assesses.
- `diagnostic.target` quotes a `common_misconceptions[].misconception` or a
  `prerequisites.assumed` entry from `audience.yaml`, verbatim. Diagnostics exist to find out
  whether the audience profile was right, so a diagnostic probing something the profile never
  claimed is untethered.
- Exactly one checkpoint per module, placed `after` it. Its `assesses` ids must belong to
  lessons in that module.
- `summative.assesses` includes at least one outcome from every module.
- `success_criteria` states what a correct response contains, not whether it is correct. It is
  written so a second person could mark the item the same way.
- `prompt` is the item as the learner sees it. Do not write the answer into the prompt.

---

## `<lesson>.plan.yaml`

Written by the lesson planner, one file per lesson. Upstream: `assessment.yaml`.

```yaml
schema_version: 1

lesson:
  id: m01-l01
  title: What is a container?
  outcomes: [m01-l01-o1, m01-l01-o2, m01-l01-o3]
  estimated_minutes: 30
  terminology_introduced: [namespace, cgroup, image]
  references_previous: [] # lesson ids
  continuity: # ? what the writer would otherwise have to read the earlier prose for
    example_domain: A single Python web service and its Postgres database
    assumed_familiar: [] # terms and skills the learner already holds coming in

sections:
  - type: introduction # see section vocabulary below
    intent: State what the learner will be able to do and why it matters here
    covers_outcomes: []
    estimated_minutes: 2
    notes_for_writer: Open with the VM misconception, do not resolve it yet

  - type: theory
    intent: Establish that isolation is a view of the host, not a copy of it
    covers_outcomes: [m01-l01-o1]
    estimated_minutes: 6
    notes_for_writer: Name namespaces before cgroups; the learner meets limits later
    diagram: # ? at most one per section
      kind: flowchart # see diagram vocabulary below
      shows: That the container's processes run on the host kernel with no guest OS between

  - type: example
    intent: Show that isolation is per-process rather than per-machine
    covers_outcomes: [m01-l01-o2]
    estimated_minutes: 4
    notes_for_writer: Transcript only; the audience has no runtime
    examples: # required on `example` sections, forbidden elsewhere
      - id: m01-l01-e1
        kind: contrasting # see example vocabulary below
        title: Two processes, two views of one machine
        demonstrates: That the same process appears under different ids inside and outside
        covers_outcomes: [m01-l01-o2]
        cases:
          - Process listing from the host
          - Process listing from inside the container
        varies: Which namespace the listing is taken from
```

### Section vocabulary

`introduction`, `motivation`, `theory`, `example`, `guided_practice`,
`independent_practice`, `reflection`, `summary`, `next_lesson`.

Sections appear in this relative order. Types may be omitted or repeated; the order of the
types that are present must not change.

### Diagram vocabulary

`flowchart`, `sequence`, `state`, `class`, `er`, `timeline`, `mindmap`, `journey`,
`gitgraph`. Each maps to the Mermaid keyword the writer opens the block with — `flowchart`,
`sequenceDiagram`, `stateDiagram-v2`, `classDiagram`, `erDiagram`, `timeline`, `mindmap`,
`journey`, `gitGraph`.

A `diagram` block is optional on any section and carries exactly two fields:

| Field | Meaning |
|---|---|
| `kind` | Which of the types above |
| `shows` | The one thing the reader takes from the picture, as a claim about the subject |

Which sections want one, and what makes a diagram worth its space, is in
[diagram-design.md](../../instructional-design/references/diagram-design.md). The writer
renders each declared diagram as a ` ```mermaid ` fence in its section, and renders no
others: the count of fences in the prose equals the count of declared diagrams. Labels are
capped — 30 characters on a node, 24 on an edge — because the renderer sizes nodes to their
text and a sentence in a box collides with its neighbours.

### Example vocabulary

`worked`, `completion`, `contrasting`, `non_example`, `analogy`. Each kind requires its own
fields and permits no other kind's fields — a `worked` example carrying `breaks_down_at` is
a mislabelled analogy.

| Kind | Required | Meaning |
|---|---|---|
| `worked` | `steps` (≥3) | Complete solution, reasoning shown at each step |
| `completion` | `steps` (≥3), `learner_completes` | Partially solved; learner finishes |
| `contrasting` | `cases` (≥2), `varies` | Cases differing in one named dimension |
| `non_example` | `why_not` | Looks like it qualifies, does not |
| `analogy` | `maps_to`, `breaks_down_at` | Mapping onto assumed prior knowledge, with its limit |

`steps` and `cases` are labels for the writer, not prose: 15 words each at most. Ids run
`<lesson-id>-e1`, `-e2`, sequentially across the lesson. A `title` carries no angle-bracket
placeholder: it becomes an `###` heading, and a heading renders as HTML where `<run-a>` is
an unknown tag and vanishes.

Rules:
- `lesson.outcomes` lists every outcome id for that lesson in `outcomes.yaml` — no more, no fewer.
- Every outcome appears in at least one section's `covers_outcomes`.
- Every section has a non-empty `covers_outcomes` except `introduction`, `summary`, `next_lesson`.
- Σ `sections[].estimated_minutes` equals `lesson.estimated_minutes`.
- `notes_for_writer` is direction, not prose. The planner writes no lesson content.
- The last lesson of the course omits `next_lesson`.
- A lesson with an outcome at `apply` or above has at least one `example` section, and at
  least one of its examples is `worked` or `completion`.
- An example's `covers_outcomes` is a non-empty subset of its section's, and every outcome
  the section claims is carried by at least one of its examples.
- Each example's `title` appears in `<lesson>.md` as an `###` heading. That is the only
  thing tying a declared type to the prose that is supposed to honour it.
- A section carries at most one `diagram`, and every declared diagram appears in the prose as
  a ` ```mermaid ` block opening with the keyword its `kind` names. The prose contains no
  Mermaid block the plan did not declare.
- `terminology_introduced` lists only terms first defined in this lesson. No term appears in
  two plans.
- `continuity` is what a lesson writer would otherwise have to read the previous lesson's
  prose to learn: the running scenario the examples sit in, and what the learner already
  holds. It is optional, and a plan without it forces its lesson to be written after the one
  before it rather than alongside it. `assumed_familiar` is empty on the first lesson of a
  course and rarely anywhere else.

---

## `<lesson>.exercises.yaml`

Written by the exercise generator, one file per lesson. Upstream: `<lesson>.plan.yaml`.

Exercises are what the learner does **after** the lesson, with the lesson closed. They are
not the practice sections inside `<lesson>.md`: those are guided, and the answer is visible a
paragraph later. An exercise has to stand on its own, which is why it carries its own `setup`
and why the solution is a separate field that can be withheld.

```yaml
schema_version: 1

lesson: m01-l01

exercises:
  - id: m01-l01-x1
    exercises: m01-l01-o3 # outcome id, apply or higher
    kind: hands_on # hands_on | analysis | design
    estimated_minutes: 8
    setup: >
      A Linux host with one container running and a shell on both the host and the container.
    task: >
      Establish, without being told, whether the process you see inside the container is the
      same process the host sees. Record what you compared.
    hints:
      - Both views can list processes. Compare what each one reports for the same program.
      - The identifier a process has is assigned by whoever is doing the looking.
    solution: >
      The worked answer, in full.
    success_criteria: >
      Reports the same program appearing under two different process ids, and attributes the
      difference to the container having its own view rather than its own copy.
```

Rules:
- Every outcome at `apply` or above has at least one exercise. Lower outcomes may have one,
  but recall is the quiz's job, not an exercise's.
- `exercises` names an outcome belonging to this lesson.
- `hints` are ordered from least to most specific, at least one, and none of them is the
  solution restated. A hint that gives the answer is not a hint.
- `setup` states what the learner needs in front of them. An exercise the learner cannot
  start is not an exercise.
- `solution` and `success_criteria` are different things: the solution is the answer, the
  criteria are what makes any answer acceptable.

---

## `<lesson>.quiz.yaml`

Written by the quiz generator, one file per lesson. Upstream: `<lesson>.plan.yaml`.

```yaml
schema_version: 1

lesson: m01-l01

items:
  - id: m01-l01-q1
    assesses: m01-l01-o1 # outcome id
    bloom: remember # must not exceed the outcome's level
    kind: multiple_choice # multiple_choice | short_answer
    prompt: "Which kernel feature limits how much memory a container may consume?"
    options:
      - text: Control groups
        correct: true
      - text: Namespaces
        correct: false
        why_wrong: >
          Namespaces control what the process can see, not how much it can use.
      - text: The hypervisor
        correct: false
        why_wrong: >
          There is no hypervisor in the container model; the container runs on the host kernel.

  - id: m01-l01-q2
    assesses: m01-l01-o2
    bloom: understand
    kind: short_answer
    prompt: "..."
    success_criteria: "..."
```

Rules:
- Every outcome of the lesson has at least one item.
- `bloom` must not exceed the level of the outcome it assesses, exactly as in
  `assessment.yaml`.
- `multiple_choice` needs at least three options, exactly one marked `correct: true`, and a
  `why_wrong` on every incorrect one. A distractor no one would pick tests nothing; the
  `why_wrong` is what forces each one to be a belief someone could actually hold.
- `short_answer` needs `success_criteria` instead of options.
- "All of the above" and "none of the above" are banned. They test reading of the option
  list rather than the subject.

---

## `project.yaml`

Written by the project designer. Upstream: `assessment.yaml`. Downstream: nothing.

The capstone is the only artefact that tests **integration**. Everything else marks one
outcome at a time, so a learner can pass every item and still be unable to do the job. Its
rubric therefore maps to `skills_unlocked` in `curriculum.yaml` — module-level skills — not
to the per-lesson outcomes. A criterion one lesson's outcome could satisfy alone belongs in
that lesson's exercises.

```yaml
schema_version: 1

project:
  title: Recommend and justify a base image for a service
  brief: >
    The task as the learner reads it. States the situation and what to hand in,
    never how to solve it.
  deliverables:
    - A written recommendation naming the image and the reference form to pin
  constraints:
    - No container runtime; work from the supplied listings
  estimated_minutes: 70

milestones:
  - id: pm1
    after: m01 # module id
    title: Account for what a running service actually ships
    task: ...
    produces: A one-page account of the isolation model the service relies on
    marked_by: [rc1] # rubric criterion ids first judgeable here
    estimated_minutes: 30

rubric:
  - id: rc1
    criterion: Attributes each observed behaviour to the mechanism producing it
    assesses_skill: Explain the container isolation model # verbatim from skills_unlocked
    module: m01
    levels:
      not_yet: Names a mechanism without tying it to an observation in the listing
      developing: Ties two of the four observations to a mechanism, one of them wrongly
      proficient: Ties every observation to a named mechanism and says what rules the other out
```

Id rules: milestones `pm<N>`, rubric criteria `rc<N>`, both sequential from 1.

Rules:
- Every `assesses_skill` appears **verbatim** in some module's `skills_unlocked`, and
  `module` names the module that declares it. A criterion matching nothing marks something
  the course never taught.
- Every skill in every module's `skills_unlocked` is named by at least one criterion. A skill
  no criterion touches means the capstone does not need that module — which is worth knowing
  before a learner spends the time, and is usually fixed upstream rather than by inventing a
  criterion.
- Exactly one milestone per module, placed `after` it, in curriculum module order.
- A milestone's `marked_by` may only cite criteria whose skill belongs to its own module or
  an earlier one. Citing a later module's skill asks for something not yet taught.
- Every rubric criterion is cited by at least one milestone. Marked but never built toward is
  the same defect in the other direction.
- Exactly three levels: `not_yet`, `developing`, `proficient`, all distinct, each stating what
  the work contains rather than how good it is. "Explains it well" is the marker's opinion;
  "names the layer carrying the largest share" is a property a second marker can find.
- Σ `milestones[].estimated_minutes` equals `project.estimated_minutes`.
- The capstone sits outside the taught-time budget, like exercises, but must not exceed the
  total taught time of the course. A capstone longer than the course preparing it is
  teaching new material, and should be a module.
- `brief` states the situation and the deliverable, never the solution.

---

## `glossary.yaml`

Merged by the orchestrator from the lesson glossary fragments. No upstream gate.

```yaml
schema_version: 1

terms:
  - term: namespace
    definition: A kernel feature that gives a process its own view of a system resource
    first_used: m01-l01 # lesson id
    aliases: [] # ? other spellings that must be normalised to `term`
```

Rules:
- One entry per term. Sorted alphabetically by `term`.
- `first_used` is the lesson whose fragment carries the term. Exactly one does.
- Definitions are one sentence, no jargon that is not itself glossed.
- A term is defined once and then reused verbatim across all lessons.
- The orchestrator writes this file. No other agent does, because more than one lesson
  writer may be running.

---

## `<lesson>.glossary.yaml`

Written by the lesson writer alongside the lesson prose, one file per lesson. Upstream: the
lesson's `.plan.yaml`.

```yaml
schema_version: 1

lesson: m01-l01
terms:
  - term: namespace
    definition: A kernel feature that gives a process its own view of a system resource
    aliases: []
```

Rules:
- `terms` is exactly the plan's `terminology_introduced` — no more, no fewer.
- No `first_used`. The file belongs to one lesson, so the field would restate the filename.
  The orchestrator sets it when it merges.
- No term appears in two lessons' fragments. A term is introduced once and reused after that,
  which is a rule about the plans; the fragments only make breaking it visible.
- `definition` is the wording the lesson prose uses verbatim.

---

## `<lesson>.md`

Written by the lesson writer. Upstream: the lesson's `.plan.yaml`.

Structure:

```markdown
# <lesson title>

By the end of this lesson you will be able to:

- <outcome statement>
- <outcome statement>

## <section heading>

...
```

Rules:
- One `#` heading, matching `lesson.title`.
- The outcome list appears immediately after the title, verbatim from `outcomes.yaml`.
- One `##` section per plan section, in plan order. No extra sections.
- One `###` heading per example declared in the plan, titled verbatim, inside its section.
- No new terminology beyond `terminology_introduced`.
- Every lesson id in the plan's `references_previous` is cited in the prose, by title and id.
- Ends with a transition to the next lesson, unless it is the last lesson.
- Formatting rules are enforced by `.github/instructions/course-content.instructions.md`.

---

## `.state/run-log.md`

Append-only. One line per agent write, newest last.

```markdown
- 2026-08-01 | audience-analyst | wrote audience.yaml | marked stale: none
- 2026-08-01 | curriculum-designer | wrote curriculum.yaml | marked stale: outcomes
- 2026-08-02 | lesson-writer | wrote m01-l01.md | glossary: +3 terms
```

Format: `- <date> | <agent name> | <action> | <consequence>`.
Never rewrite or reorder existing lines.
