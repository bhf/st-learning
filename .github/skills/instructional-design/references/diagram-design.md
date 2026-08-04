# Diagram Design

A learner given a picture alongside the words builds a better model than a learner given the
words twice. The two arrive through different channels and are held separately, so a diagram
buys comprehension that no amount of extra prose can. This is the strongest single effect
available to a course author, and it is the one generated material most often skips, because
prose is easier to produce than a considered picture.

It is also easy to spend. A diagram that restates the paragraph above it costs working
memory and returns nothing — the learner reads the text, reads the picture, and reconciles
two accounts of the same thing. So the question is never "could this have a diagram" but
"what does the diagram carry that the sentence could not".

## When a diagram earns its place

Reach for one whenever the content has a shape:

| The prose describes | Draw |
|---|---|
| Parts that contain or sit inside other parts | `flowchart` with `subgraph` |
| Something moving through stages, or a decision that branches | `flowchart` |
| Two or more actors exchanging messages over time | `sequence` |
| A thing that is in one of several conditions and moves between them | `state` |
| Entities and how they relate, with cardinality | `er` |
| Types, their fields, and what inherits from what | `class` |
| Events in order along a fixed axis of time | `timeline` |
| A hierarchy of ideas with no flow through it | `mindmap` |

Three or more related things is the usual threshold. Two boxes and an arrow is a sentence
that has been drawn.

Skip the diagram when the content is a list, a definition, a single command, or a
comparison of two values. A table beats a diagram for anything that is really rows and
columns, and prose beats both for anything that is really an argument.

## What kills a generated diagram

**Long labels.** The renderer sizes each node to fit its text, so a label that is a sentence
pushes the whole layout apart and the edges cross what is left. Node labels name the thing —
30 characters at most, four words is a comfortable ceiling. Edge labels name the action —
24 characters at most. Everything else belongs in the paragraph.

**Too many nodes.** Past nine or so, the automatic layout stops producing anything a reader
can follow, and the diagram has stopped being one idea. Two diagrams each making one point
beat one diagram making both.

**Detail the lesson has not reached.** A diagram showing every component of the system is a
reference architecture. Draw only what this lesson's outcomes need, even if you know more.

**Meaning carried by colour or style.** Invisible to some readers, and to every screen
reader. If the diagram needs a distinction, name it in a label or split the nodes.

## What a planner writes down

The plan declares the diagram; the writer draws it. Two fields:

- `kind` — which of the types above.
- `shows` — the one thing the reader should take from the picture, phrased as a claim about
  the subject rather than a description of the drawing. "Which process the packet is
  delivered to once the namespace is in place" is a `shows`. "A flowchart of the network
  stack" is a title.

If `shows` restates the section's `intent` in different words, the diagram is a
restatement of the section and should be cut. If it cannot be written at all, there is no
picture to draw yet — the section is an argument, not a structure.

At most one diagram per section. A section carrying two is usually two sections.

## Placement

A diagram belongs in the section whose point it carries, after that point has been stated in
prose and before the detail that follows from it. Learners who see the picture first read it
without knowing what to look for; learners who see it last have already done the assembling
by hand.

`introduction`, `summary`, and `next_lesson` sections rarely need one. `theory` sections most
often do, and a `theory` section describing a structure with no diagram is the most common
missed opportunity in a course.
