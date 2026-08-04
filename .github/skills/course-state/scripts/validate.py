#!/usr/bin/env python3
"""Validate course state against the course-state contract.

Usage:
    python3 validate.py                    # validate every course under courses/
    python3 validate.py courses/my-course  # validate one course
    python3 validate.py -v                 # also print each passing check

Exit codes: 0 = all checks passed, 1 = failures found, 2 = could not run.

Requires PyYAML. The validation hook looks for an interpreter that has it, in this
order: $COURSE_VALIDATE_PYTHON, .venv/bin/python, python3. To set up a workspace venv:

    python3 -m venv .venv && .venv/bin/pip install pyyaml
"""

from __future__ import annotations

import argparse
import os
import re
import sys

try:
    import yaml
except ImportError:
    sys.stderr.write(
        "PyYAML is required. See the header of this file for a venv one-liner.\n"
    )
    raise SystemExit(2)

SECTION_ORDER = [
    "introduction",
    "motivation",
    "theory",
    "example",
    "guided_practice",
    "independent_practice",
    "reflection",
    "summary",
    "next_lesson",
]
OUTCOME_EXEMPT = {"introduction", "summary", "next_lesson"}
# Ordered, because an assessment item may sit at or below the level of the outcome it
# assesses but never above it.
BLOOM_ORDER = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
BLOOM_LEVELS = set(BLOOM_ORDER)
ASSESSMENT_KINDS = {"question", "task", "prediction", "comparison", "scenario"}
EXERCISE_KINDS = {"hands_on", "analysis", "design"}
QUIZ_KINDS = {"multiple_choice", "short_answer"}
# Each kind's required fields. A kind permits no other kind's fields, so a `worked` example
# carrying `breaks_down_at` fails as the mislabelled analogy it is.
EXAMPLE_FIELDS = {
    "worked": {"steps"},
    "completion": {"steps", "learner_completes"},
    "contrasting": {"cases", "varies"},
    "non_example": {"why_not"},
    "analogy": {"maps_to", "breaks_down_at"},
}
EXAMPLE_KINDS = set(EXAMPLE_FIELDS)
EXAMPLE_OPTIONAL = set().union(*EXAMPLE_FIELDS.values())
# Only these two show the learner how the thing is done. The rest explain, compare and
# bound it, which is not enough on its own once an outcome asks for performance.
EXAMPLE_PROCEDURAL = {"worked", "completion"}
# A procedure with fewer steps than this is a definition with a colon.
MIN_EXAMPLE_STEPS = 3
RUBRIC_LEVELS = ("not_yet", "developing", "proficient")
# A rubric level naming the marker's opinion instead of a property of the work cannot be
# applied the same way by two markers, which is the whole point of having levels.
RUBRIC_VAGUE = re.compile(
    r"\b(good|well|excellent|poor|adequate|satisfactory|properly|correctly|"
    r"appropriately|effectively|thoroughly|sufficient|strong|weak)\b",
    re.I,
)
# `steps` and `cases` are labels for the writer. Past this length the planner is writing
# the lesson, which is the other agent's job.
MAX_LABEL_WORDS = 15
# Mermaid is the only diagram format, so a diagram is regenerated with the lesson that
# carries it. Each plan `kind` maps to the keywords the block may open with.
DIAGRAM_KEYWORDS = {
    "flowchart": ("flowchart", "graph"),
    "sequence": ("sequenceDiagram",),
    "state": ("stateDiagram-v2", "stateDiagram"),
    "class": ("classDiagram",),
    "er": ("erDiagram",),
    "timeline": ("timeline",),
    "mindmap": ("mindmap",),
    "journey": ("journey",),
    "gitgraph": ("gitGraph",),
}
DIAGRAM_FIELDS = {"kind", "shows"}
# The renderer sizes each node to fit its text, so a label that is a sentence pushes the
# layout apart and the edges cross whatever room is left. Labels name the thing; the
# paragraph around the diagram does the explaining.
MAX_DIAGRAM_LABEL_CHARS = 30
MAX_DIAGRAM_EDGE_LABEL_CHARS = 24
# Past this the automatic layout stops producing anything followable, and the diagram has
# stopped being one idea.
MAX_DIAGRAM_NODES = 12
MERMAID_BLOCK = re.compile(r"^```mermaid[^\n]*\n(.*?)^```", re.M | re.S)
# Node text between the shape delimiters. `>` is deliberately not an opener: it would match
# the head of every `-->` arrow and swallow the node after it.
DIAGRAM_NODE_LABEL = re.compile(
    r'(?:\[\[|\[\(|\(\(|\{\{|\[|\(|\{)\s*"?(.*?)"?\s*(?:\]\]|\)\]|\)\)|\}\}|\]|\)|\})'
)
DIAGRAM_EDGE_LABEL = re.compile(r'\|\s*"?(.*?)"?\s*\|')
# A sequence diagram carries its text after the arrow rather than inside a shape.
DIAGRAM_MESSAGE = re.compile(r"(?:--?>>|--?>|--?x|--?\)|<<-->>|<<->>)[^:]*:\s*(.+)$")
# Below `apply` there is nothing to practise, so recall outcomes are the quiz's job.
PRACTICE_FLOOR = BLOOM_ORDER.index("apply")
LAZY_OPTION = re.compile(r"^\s*(all|none|any) of (the|these) above", re.I)
BLOOM_VERB_DATA = ".github/skills/instructional-design/assets/bloom-verbs.yaml"
FALLBACK_BANNED = {"understand", "know", "learn", "appreciate", "comprehend", "grasp"}
# Each of these tells a stuck learner their difficulty is not real. "simply" and "easy" were
# here too and are not any more: they are also the natural way to describe an idea once it
# has landed, and that line is drawn by the exemplar in house-style.yaml rather than by a
# regex that cannot tell the two uses apart.
BANNED_PROSE = re.compile(r"\b(just|obviously|of course)\b", re.I)
EMOJI = re.compile("[\U0001f300-\U0001faff\u2600-\u27bf]")
STAGE_ORDER = ["audience", "curriculum", "outcomes", "assessment"]
# `cognitive_load` is a budget set during curriculum design, before any lesson is planned.
# These are the ceilings on new terminology it commits the module to. The count is derived
# from the plans rather than stored, so it cannot drift.
LOAD_BANDS = {"low": 6, "medium": 10, "high": 15}
OUTCOMES_PREAMBLE = "By the end of this lesson you will be able to:"
TIME_TOLERANCE = 0.15


class Report:
    def __init__(self, verbose: bool, strict: bool = False) -> None:
        self.verbose = verbose
        self.strict = strict
        self.failures: list[str] = []
        self.warnings: list[str] = []
        self.passed = 0
        # Lesson and module ids are only unique within a course, so a message naming
        # `m01-l02` is ambiguous once more than one course is in scope.
        self.scope = ""

    def check(self, ok: bool, code: str, message: str, transient: bool = False) -> bool:
        """A transient check can be legitimately false midway through a write procedure,
        so by default it warns. --strict promotes it to a failure for end-of-run checks."""
        if self.scope:
            message = f"{self.scope}: {message}"
        if ok:
            self.passed += 1
            if self.verbose:
                print(f"  PASS  [{code}] {message}")
        elif transient and not self.strict:
            self.warnings.append(f"[{code}] {message}")
            print(f"  WARN  [{code}] {message}")
        else:
            self.failures.append(f"[{code}] {message}")
            print(f"  FAIL  [{code}] {message}")
        return bool(ok)


class CourseFileError(Exception):
    """A file that cannot be read as the shape the rest of the validator assumes."""

    def __init__(self, path: str, detail: str) -> None:
        super().__init__(detail)
        self.path = path
        self.detail = detail


def load(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" at line {mark.line + 1}, column {mark.column + 1}" if mark else ""
        raise CourseFileError(path, f"will not parse{where}: {getattr(exc, 'problem', exc)}")
    if not isinstance(data, dict):
        found = "nothing" if data is None else type(data).__name__
        raise CourseFileError(path, f"expected a mapping at the top level, found {found}")
    trail = unquoted_colon(data)
    if trail:
        raise CourseFileError(
            path,
            f"the list item at {trail} parsed as a mapping, not a string. A colon "
            "followed by a space starts a key in YAML. Quote the whole item.",
        )
    return data


def unquoted_colon(node: object, trail: str = "") -> str:
    """Find a list item that became a mapping because a colon was left unquoted.

    `- Structure git gives a message: subject, blank line, body` is valid YAML, so the
    parser accepts it, turns it into a mapping, and the mistake surfaces hundreds of checks
    later as a type error naming neither the file nor the line. Every mapping these schemas
    actually use is keyed by a short snake_case field name, so a lone key with a space in it
    is this mistake and not a schema the validator has yet to learn about.
    """
    if isinstance(node, dict):
        for key, value in node.items():
            found = unquoted_colon(value, f"{trail}.{key}" if trail else str(key))
            if found:
                return found
    elif isinstance(node, list):
        for index, item in enumerate(node):
            here = f"{trail}[{index}]"
            if isinstance(item, dict) and len(item) == 1:
                only = next(iter(item))
                if isinstance(only, str) and " " in only:
                    return here
            found = unquoted_colon(item, here)
            if found:
                return found
    return ""


def parse_minutes(text: str) -> int | None:
    """Pull a total minute budget out of a free-text time_available field."""
    if not isinstance(text, str):
        return None
    hours = re.search(r"(\d+(?:\.\d+)?)\s*hour", text, re.I)
    minutes = re.search(r"(\d+)\s*minutes?\s*total", text, re.I)
    if minutes:
        return int(minutes.group(1))
    if hours:
        return int(float(hours.group(1)) * 60)
    return None


def opening_fences(markdown: str) -> list[str]:
    """Return the info string of each opening fence. Closing fences are skipped."""
    return re.findall(r"^```(.*)$", markdown, re.M)[::2]


def diagram_statements(source: str) -> list[str]:
    """A Mermaid body with comments, directives and accessibility text removed.

    `accTitle` and `accDescr` are prose on purpose — they are read out in place of the
    picture — so measuring them as labels would fail every diagram that carries one.
    """
    statements: list[str] = []
    in_acc_block = False
    for raw in source.splitlines():
        line = raw.strip()
        if in_acc_block:
            in_acc_block = "}" not in line
            continue
        if line.startswith("accDescr") and "{" in line:
            in_acc_block = "}" not in line
            continue
        if not line or line.startswith("%%") or line.startswith(("accTitle:", "accDescr:")):
            continue
        statements.append(line)
    return statements


def label_width(text: str) -> int:
    """Width of the widest rendered line of a label, which is what sets the node's size."""
    return max((len(part.strip()) for part in re.split(r"<br\s*/?>", text)), default=0)


def diagram_labels(statements: list[str], sequence: bool) -> tuple[list[str], list[str], list[str]]:
    """Split a diagram's text into node labels, edge labels, and sequence messages."""
    nodes: list[str] = []
    edges: list[str] = []
    messages: list[str] = []
    for line in statements:
        edges += DIAGRAM_EDGE_LABEL.findall(line)
        rest = DIAGRAM_EDGE_LABEL.sub(" ", line)
        if sequence:
            messages += DIAGRAM_MESSAGE.findall(rest)
        nodes += DIAGRAM_NODE_LABEL.findall(rest)
    return (
        [n.strip() for n in nodes if n.strip()],
        [e.strip() for e in edges if e.strip()],
        [m.strip() for m in messages if m.strip()],
    )


def validate_diagrams(sections: list[dict], lid: str, report: Report) -> list[str]:
    """Check each declared diagram's shape, and return their kinds in section order."""
    kinds: list[str] = []
    for index, section in enumerate(sections):
        diagram = section.get("diagram")
        if diagram is None:
            continue
        where = f"{section['type']} section {index + 1} [{lid}]"
        if not report.check(isinstance(diagram, dict), "dgm", f"diagram is a mapping in {where}"):
            continue
        kind = diagram.get("kind")
        report.check(
            kind in DIAGRAM_KEYWORDS, "dgm", f"diagram kind '{kind}' in vocabulary in {where}"
        )
        report.check(
            bool(str(diagram.get("shows") or "").strip()),
            "dgm",
            f"diagram says what it shows in {where}",
        )
        report.check(
            set(diagram) <= DIAGRAM_FIELDS,
            "dgm",
            f"diagram carries only {sorted(DIAGRAM_FIELDS)} in {where}",
        )
        kinds.append(kind)
    return kinds


def load_bloom_verbs() -> tuple[dict[str, set[str]], set[str]]:
    """Map each verb to the levels that list it, plus the banned verb set.

    Falls back to a minimal banned list when the instructional-design skill is
    absent, so the validator still runs in a workspace without it.
    """
    if not os.path.isfile(BLOOM_VERB_DATA):
        return {}, FALLBACK_BANNED

    data = load(BLOOM_VERB_DATA)
    verbs: dict[str, set[str]] = {}
    for level, block in data["levels"].items():
        for verb in block["verbs"]:
            verbs.setdefault(verb.lower(), set()).add(level)
    return verbs, {v.lower() for v in data["banned"]}


def prose_of(markdown: str) -> str:
    """Strip code fences, the outcomes list, headings, list items and table rows."""
    body = re.sub(r"```.*?```", "", markdown, flags=re.S)
    body = body.split(OUTCOMES_PREAMBLE, 1)[-1]
    return re.sub(r"^[#\-*|>].*$", "", body, flags=re.M)


def sentences(prose: str) -> list[str]:
    parts = re.split(r"(?<=[.?!])\s+", prose)
    return [s.strip() for s in parts if len(s.split()) > 1]


def validate_audience(audience: dict, report: Report) -> None:
    """Checks needing only audience.yaml, so they also run on a partial course."""
    report.check(audience.get("schema_version") == 1, "1", "schema_version: 1 in audience.yaml")
    profile = audience["learner_profile"]
    report.check(
        len(profile["common_misconceptions"]) >= 3, "aud", "at least 3 common_misconceptions"
    )
    report.check(
        not (set(profile["prerequisites"]["assumed"]) & set(profile["prerequisites"]["must_teach"])),
        "aud",
        "prerequisites assumed and must_teach are disjoint",
    )


def validate_assessment(
    assessment: dict, outcomes: dict, audience: dict, course: dict, report: Report
) -> None:
    """Assessment is designed between outcomes and lesson planning, so every check here
    compares it against outcomes.yaml and audience.yaml rather than against any lesson."""
    report.check(
        assessment.get("schema_version") == 1, "1", "schema_version: 1 in assessment.yaml"
    )

    outcome_bloom = {o["id"]: o["bloom"] for lp in outcomes["lessons"] for o in lp["outcomes"]}
    outcome_lesson = {o["id"]: lp["id"] for lp in outcomes["lessons"] for o in lp["outcomes"]}
    lesson_module = {l["id"]: m["id"] for m in course["modules"] for l in m["lessons"]}
    module_outcomes: dict[str, set[str]] = {m["id"]: set() for m in course["modules"]}
    for oid, lid in outcome_lesson.items():
        if lid in lesson_module:
            module_outcomes[lesson_module[lid]].add(oid)

    # --- diagnostic ------------------------------------------------------
    # A diagnostic exists to test whether the audience profile was right, so it may only
    # probe something that profile actually claims.
    profile = audience["learner_profile"]
    targets = {m["misconception"] for m in profile["common_misconceptions"]} | set(
        profile["prerequisites"]["assumed"]
    )
    items = (assessment.get("diagnostic") or {}).get("items") or []
    report.check(bool(items), "asm", "at least one diagnostic item")
    for item in items:
        report.check(
            re.fullmatch(r"dg\d+", str(item.get("id"))) is not None,
            "id",
            f"diagnostic id format {item.get('id')}",
        )
        report.check(
            item.get("probes") in {"misconception", "prerequisite"},
            "asm",
            f"probes is misconception or prerequisite [{item.get('id')}]",
        )
        report.check(
            item.get("target") in targets,
            "asm",
            f"target quotes audience.yaml verbatim [{item.get('id')}]",
        )

    # --- formative -------------------------------------------------------
    assessed: set[str] = set()
    for item in assessment.get("formative") or []:
        iid = item.get("id")
        oid = item.get("assesses")
        known = report.check(
            oid in outcome_bloom, "asm", f"assesses an outcome that exists [{iid}]"
        )
        report.check(item.get("kind") in ASSESSMENT_KINDS, "asm", f"kind valid [{iid}]")
        level_ok = report.check(item.get("bloom") in BLOOM_LEVELS, "asm", f"bloom valid [{iid}]")
        report.check(bool(item.get("prompt")), "asm", f"prompt present [{iid}]")
        report.check(bool(item.get("success_criteria")), "asm", f"success_criteria present [{iid}]")
        if not known:
            continue
        assessed.add(oid)
        report.check(
            re.fullmatch(rf"{outcome_lesson[oid]}-a\d+", str(iid)) is not None,
            "id",
            f"formative id names the lesson owning {oid} [{iid}]",
        )
        if level_ok:
            report.check(
                BLOOM_ORDER.index(item["bloom"]) <= BLOOM_ORDER.index(outcome_bloom[oid]),
                "asm",
                f"bloom '{item['bloom']}' does not exceed outcome '{outcome_bloom[oid]}' [{iid}]",
            )
    for oid in outcome_bloom:
        report.check(oid in assessed, "asm", f"outcome has a formative item [{oid}]")

    # --- checkpoints -----------------------------------------------------
    checked_modules: set[str] = set()
    for cp in assessment.get("checkpoints") or []:
        cid = cp.get("id")
        mid = cp.get("after")
        exists = report.check(
            mid in module_outcomes, "asm", f"checkpoint follows a module that exists [{cid}]"
        )
        report.check(cid == f"cp-{mid}", "id", f"checkpoint id format [{cid}]")
        report.check(bool(cp.get("success_criteria")), "asm", f"success_criteria present [{cid}]")
        if not exists:
            continue
        checked_modules.add(mid)
        stray = [o for o in cp.get("assesses") or [] if o not in module_outcomes[mid]]
        report.check(bool(cp.get("assesses")), "asm", f"checkpoint assesses an outcome [{cid}]")
        report.check(not stray, "asm", f"checkpoint outcomes belong to {mid}, stray {stray} [{cid}]")
    for mid in module_outcomes:
        report.check(mid in checked_modules, "asm", f"module {mid} has a checkpoint")

    # --- summative -------------------------------------------------------
    summative = assessment.get("summative") or {}
    covered = set(summative.get("assesses") or [])
    report.check(bool(summative.get("prompt")), "asm", "summative prompt present")
    report.check(bool(summative.get("success_criteria")), "asm", "summative success_criteria present")
    unknown = sorted(covered - set(outcome_bloom))
    report.check(not unknown, "asm", f"summative outcome ids exist, unknown {unknown}")
    for mid, ids in module_outcomes.items():
        report.check(bool(ids & covered), "asm", f"summative covers module {mid}")


def validate_exercises(
    doc: dict, lid: str, lesson_outcomes: set[str], outcome_bloom: dict[str, str], report: Report
) -> None:
    """Exercises are done with the lesson closed, so each one must stand on its own."""
    report.check(doc.get("schema_version") == 1, "1", f"schema_version: 1 in {lid} exercises")
    report.check(doc.get("lesson") == lid, "ex", f"exercises lesson field is {lid}")

    exercised: set[str] = set()
    for ex in doc.get("exercises") or []:
        xid = ex.get("id")
        oid = ex.get("exercises")
        known = report.check(
            oid in lesson_outcomes, "ex", f"exercises an outcome of {lid} [{xid}]"
        )
        report.check(
            re.fullmatch(rf"{lid}-x\d+", str(xid)) is not None, "id", f"exercise id format [{xid}]"
        )
        report.check(ex.get("kind") in EXERCISE_KINDS, "ex", f"kind valid [{xid}]")
        report.check(
            isinstance(ex.get("estimated_minutes"), int) and ex["estimated_minutes"] > 0,
            "ex",
            f"estimated_minutes is a positive integer [{xid}]",
        )
        for field in ("setup", "task", "solution", "success_criteria"):
            report.check(bool(ex.get(field)), "ex", f"{field} present [{xid}]")
        hints = ex.get("hints") or []
        report.check(bool(hints), "ex", f"at least one hint [{xid}]")
        solution = str(ex.get("solution") or "").strip()
        report.check(
            all(str(h).strip() != solution for h in hints),
            "ex",
            f"no hint restates the solution [{xid}]",
        )
        if known:
            exercised.add(oid)
            report.check(
                BLOOM_ORDER.index(outcome_bloom[oid]) >= PRACTICE_FLOOR,
                "ex",
                f"exercises an apply-or-higher outcome, {oid} is {outcome_bloom[oid]} [{xid}]",
            )

    for oid in sorted(lesson_outcomes):
        if BLOOM_ORDER.index(outcome_bloom[oid]) >= PRACTICE_FLOOR:
            report.check(oid in exercised, "ex", f"apply-or-higher outcome has an exercise [{oid}]")


def validate_quiz(
    doc: dict, lid: str, lesson_outcomes: set[str], outcome_bloom: dict[str, str], report: Report
) -> None:
    report.check(doc.get("schema_version") == 1, "1", f"schema_version: 1 in {lid} quiz")
    report.check(doc.get("lesson") == lid, "qz", f"quiz lesson field is {lid}")

    assessed: set[str] = set()
    for item in doc.get("items") or []:
        qid = item.get("id")
        oid = item.get("assesses")
        known = report.check(oid in lesson_outcomes, "qz", f"assesses an outcome of {lid} [{qid}]")
        report.check(
            re.fullmatch(rf"{lid}-q\d+", str(qid)) is not None, "id", f"quiz id format [{qid}]"
        )
        kind = item.get("kind")
        report.check(kind in QUIZ_KINDS, "qz", f"kind valid [{qid}]")
        report.check(bool(item.get("prompt")), "qz", f"prompt present [{qid}]")
        level_ok = report.check(item.get("bloom") in BLOOM_LEVELS, "qz", f"bloom valid [{qid}]")
        if known:
            assessed.add(oid)
            if level_ok:
                report.check(
                    BLOOM_ORDER.index(item["bloom"]) <= BLOOM_ORDER.index(outcome_bloom[oid]),
                    "qz",
                    f"bloom '{item['bloom']}' does not exceed outcome "
                    f"'{outcome_bloom[oid]}' [{qid}]",
                )

        if kind == "multiple_choice":
            options = item.get("options") or []
            report.check(len(options) >= 3, "qz", f"at least three options [{qid}]")
            correct = [o for o in options if o.get("correct")]
            report.check(len(correct) == 1, "qz", f"exactly one correct option [{qid}]")
            # A distractor nobody would pick tests nothing. Requiring why_wrong is what
            # forces each one to be a belief someone could actually hold.
            report.check(
                all(o.get("why_wrong") for o in options if not o.get("correct")),
                "qz",
                f"every incorrect option explains why it is wrong [{qid}]",
            )
            report.check(
                not any(LAZY_OPTION.match(str(o.get("text", ""))) for o in options),
                "qz",
                f"no all/none-of-the-above option [{qid}]",
            )
        elif kind == "short_answer":
            report.check(
                bool(item.get("success_criteria")), "qz", f"success_criteria present [{qid}]"
            )

    for oid in sorted(lesson_outcomes):
        report.check(oid in assessed, "qz", f"outcome has a quiz item [{oid}]")


def validate_examples(
    secs: list[dict],
    lid: str,
    lesson_outcomes: set[str],
    outcome_bloom: dict[str, str],
    report: Report,
) -> list[str]:
    """Type and count the examples declared across one lesson plan's sections.

    Returns the titles that the lesson prose must carry as `###` headings. Examples are
    not their own artefact: they cannot be regenerated without rewriting the paragraphs
    around them. So the type lives in the plan and the title is what ties it to the prose.
    """
    titles: list[str] = []
    kinds: list[str] = []
    seen: set[str] = set()

    for sec in secs:
        declared = sec.get("examples") or []
        if sec["type"] != "example":
            report.check(
                not declared, "exm", f"non-example section declares no examples [{lid}]"
            )
            continue
        if not report.check(bool(declared), "exm", f"example section declares examples [{lid}]"):
            continue

        section_outcomes = set(sec.get("covers_outcomes") or [])
        carried: set[str] = set()
        for example in declared:
            eid = str(example.get("id", "?"))
            report.check(
                re.fullmatch(rf"{re.escape(lid)}-e\d+", eid) is not None
                and eid not in seen,
                "exm",
                f"example id well formed and unique [{eid}]",
            )
            seen.add(eid)
            kind = example.get("kind")
            if not report.check(kind in EXAMPLE_KINDS, "exm", f"example kind in vocabulary [{eid}]"):
                continue
            kinds.append(kind)

            report.check(bool(example.get("title")), "exm", f"example has a title [{eid}]")
            # The title becomes an `###` heading. Angle-bracket placeholders are the house
            # style everywhere else, but a heading renders as HTML, where `<run-a>` is an
            # unknown tag and disappears, leaving a hole in the learner's contents list.
            report.check(
                not re.search(r"<[^>]+>", str(example.get("title", ""))),
                "exm",
                f"title has no angle-bracket placeholder [{eid}]",
            )
            # The field that separates demonstration from decoration: what this shows
            # that the theory section could not.
            report.check(
                bool(example.get("demonstrates")), "exm", f"example states what it demonstrates [{eid}]"
            )
            if example.get("title"):
                titles.append(str(example["title"]))

            covers = set(example.get("covers_outcomes") or [])
            report.check(bool(covers), "exm", f"example covers an outcome [{eid}]")
            report.check(
                covers <= section_outcomes,
                "exm",
                f"example outcomes within its section's [{eid}]",
            )
            carried |= covers

            required = EXAMPLE_FIELDS[kind]
            report.check(
                all(example.get(f) for f in required),
                "exm",
                f"{kind} example has {', '.join(sorted(required))} [{eid}]",
            )
            # Fields belonging to another kind mean the example is mislabelled, and a
            # wrong label is worse than none: it satisfies the mix check dishonestly.
            foreign = sorted((EXAMPLE_OPTIONAL - required) & set(example))
            report.check(
                not foreign, "exm", f"no fields from another kind {foreign or ''} [{eid}]"
            )

            if kind in EXAMPLE_PROCEDURAL:
                steps = example.get("steps") or []
                report.check(
                    len(steps) >= MIN_EXAMPLE_STEPS,
                    "exm",
                    f"{kind} example has {len(steps)} steps, needs {MIN_EXAMPLE_STEPS} [{eid}]",
                )
            if kind == "contrasting":
                cases = example.get("cases") or []
                report.check(len(cases) >= 2, "exm", f"contrasting example has 2+ cases [{eid}]")

            labels = (example.get("steps") or []) + (example.get("cases") or [])
            report.check(
                all(len(str(label).split()) <= MAX_LABEL_WORDS for label in labels),
                "exm",
                f"step and case labels stay under {MAX_LABEL_WORDS} words [{eid}]",
            )

        report.check(
            section_outcomes <= carried,
            "exm",
            f"every outcome the example section claims is carried by an example [{lid}]",
        )

    # The triviality rule. An analogy explains what the thing is like; a non-example and a
    # contrast bound it. None of them shows the learner how it is done, so an outcome that
    # asks for performance is not served by a lesson carrying only those.
    performs = any(
        BLOOM_ORDER.index(outcome_bloom[o]) >= PRACTICE_FLOOR
        for o in lesson_outcomes
        if o in outcome_bloom
    )
    if performs:
        report.check(bool(kinds), "exm", f"lesson at apply or above has an example [{lid}]")
        report.check(
            any(k in EXAMPLE_PROCEDURAL for k in kinds),
            "exm",
            f"lesson at apply or above has a worked or completion example [{lid}]",
        )
    return titles


def validate_project(project: dict, curriculum: dict, report: Report) -> None:
    """Check the capstone against the module skills it claims to integrate.

    The rubric maps to `skills_unlocked` rather than to outcomes on purpose. Everything
    else in the course marks one outcome at a time, so a learner can pass every item and
    still be unable to do the job. The capstone is the only artefact testing integration.
    """
    report.check(project.get("schema_version") == 1, "prj", "project schema_version is 1")
    meta = project.get("project") or {}
    for field in ("title", "brief", "deliverables", "constraints", "estimated_minutes"):
        report.check(bool(meta.get(field)), "prj", f"project.{field} present")

    modules = curriculum["modules"]
    module_ids = [m["id"] for m in modules]
    # skill -> the module declaring it. Two modules claiming the same skill would make
    # `module` on a criterion ambiguous, so that is a failure in its own right.
    skill_owner: dict[str, str] = {}
    for module in modules:
        for skill in module.get("skills_unlocked") or []:
            report.check(
                skill not in skill_owner,
                "prj",
                f"skill declared by one module only [{skill}]",
            )
            skill_owner[skill] = module["id"]

    rubric = project.get("rubric") or []
    report.check(bool(rubric), "prj", "project has a rubric")
    criterion_module: dict[str, str] = {}
    covered_skills: set[str] = set()
    for position, item in enumerate(rubric, start=1):
        rid = str(item.get("id", "?"))
        # Sequential from 1 implies unique, so there is no separate uniqueness check here.
        report.check(rid == f"rc{position}", "prj", f"rubric id sequential [{rid}]")
        report.check(bool(item.get("criterion")), "prj", f"criterion stated [{rid}]")

        skill = item.get("assesses_skill")
        # Orphan criterion: the capstone marks something the course never taught.
        owner = skill_owner.get(skill)
        if report.check(
            owner is not None, "prj", f"assesses a skill some module unlocks [{rid}]"
        ):
            covered_skills.add(skill)
            criterion_module[rid] = owner
            report.check(
                item.get("module") == owner,
                "prj",
                f"module '{item.get('module')}' owns that skill, expected '{owner}' [{rid}]",
            )

        levels = item.get("levels") or {}
        report.check(
            set(levels) == set(RUBRIC_LEVELS), "prj", f"exactly the three levels [{rid}]"
        )
        text = [str(levels[k]) for k in RUBRIC_LEVELS if levels.get(k)]
        report.check(len(text) == len(RUBRIC_LEVELS), "prj", f"every level described [{rid}]")
        report.check(len(set(text)) == len(text), "prj", f"levels are distinct [{rid}]")
        # A level naming the marker's opinion rather than a property of the work cannot
        # be applied the same way twice. This is the defect rubrics fail on most.
        vague = sorted({w.lower() for level in text for w in RUBRIC_VAGUE.findall(level)})
        report.check(not vague, "prj", f"levels describe the work, not its quality {vague or ''} [{rid}]")

    # Unassessed skill: the course claims something the capstone never asks for.
    for skill, owner in sorted(skill_owner.items()):
        report.check(
            skill in covered_skills,
            "prj",
            f"skill has a rubric criterion [{owner}: {skill}]",
        )

    milestones = project.get("milestones") or []
    report.check(
        [m.get("after") for m in milestones] == module_ids,
        "prj",
        "one milestone per module, in curriculum order",
    )
    cited: set[str] = set()
    for position, milestone in enumerate(milestones, start=1):
        mid = str(milestone.get("id", "?"))
        report.check(mid == f"pm{position}", "prj", f"milestone id sequential [{mid}]")
        for field in ("title", "task", "produces", "estimated_minutes"):
            report.check(bool(milestone.get(field)), "prj", f"milestone.{field} present [{mid}]")

        after = milestone.get("after")
        reach = module_ids.index(after) if after in module_ids else -1
        marked_by = milestone.get("marked_by") or []
        report.check(bool(marked_by), "prj", f"milestone is marked by a criterion [{mid}]")
        for rid in marked_by:
            cited.add(rid)
            if not report.check(rid in criterion_module, "prj", f"cites a real criterion [{mid}: {rid}]"):
                continue
            # A milestone asking for a skill from a later module is asking for something
            # the learner has not been taught yet.
            report.check(
                module_ids.index(criterion_module[rid]) <= reach,
                "prj",
                f"criterion {rid} needs {criterion_module[rid]}, milestone sits after {after} [{mid}]",
            )

    for rid in sorted(criterion_module):
        report.check(rid in cited, "prj", f"criterion is built toward by a milestone [{rid}]")

    total = sum(m.get("estimated_minutes", 0) for m in milestones)
    report.check(
        total == meta.get("estimated_minutes"),
        "prj",
        f"milestones sum {total} == project minutes {meta.get('estimated_minutes')}",
    )
    # Outside the taught-time budget, like exercises, but not unbounded: a capstone longer
    # than the course preparing it is teaching new material and should be a module.
    taught = sum(m["estimated_minutes"] for m in modules)
    report.check(
        total <= taught,
        "prj",
        f"capstone {total}min does not exceed {taught}min of teaching",
    )


def term_forms(entry: dict) -> list[str]:
    return [str(entry["term"]).lower()] + [str(a).lower() for a in (entry.get("aliases") or [])]


def mentions(forms: list[str], text: str) -> bool:
    """Anchored at the start of a word only, so an inflection still counts as a mention.

    `layer` is met by "layers" and by "layered". It is not met by "multilayer", which is a
    different word rather than the same one used again.
    """
    return any(re.search(r"\b" + re.escape(f), text) for f in forms)


def validate_spacing(
    root: str,
    manifest: dict,
    glossary: dict,
    curriculum: dict,
    project_path: str,
    report: Report,
) -> None:
    """Count whether the course ever returns to what it taught.

    Introducing a term is cheap and feels like progress. Retaining it is what costs, and the
    two things a course can do about that — make the learner produce the term, and put it in
    front of them again later — are both countable. So neither needs a reviewer agent, and
    neither can be satisfied by an agent asserting it happened.
    """
    order = list(manifest)
    # Only material the learner sees. A plan is not evidence of anything: nobody reads it.
    learner_text: dict[str, dict[str, str]] = {}
    for lid, lesson in manifest.items():
        seen = {}
        for kind in ("content", "exercises", "quiz"):
            entry = lesson.get(kind) or {}
            path = os.path.join(root, entry["path"]) if entry.get("path") else ""
            if path and os.path.isfile(path):
                with open(path, encoding="utf-8") as handle:
                    seen[kind] = handle.read().lower()
        learner_text[lid] = seen

    capstone = ""
    if os.path.isfile(project_path):
        with open(project_path, encoding="utf-8") as handle:
            capstone = handle.read().lower()

    def current(lid: str, kind: str) -> bool:
        return (manifest[lid].get(kind) or {}).get("status") == "current"

    for entry in glossary["terms"]:
        term = entry["term"]
        forms = term_forms(entry)
        first = entry.get("first_used")
        if first not in manifest:
            continue  # the first_used check owns that failure; do not report it twice
        at = order.index(first)

        # Retrieval: re-reading a term is not retrieval. The learner has to produce it, and
        # the only places in a course where they are asked to are the exercises and the quiz.
        report.check(
            any(
                mentions(forms, learner_text[lid].get(kind, ""))
                for lid in order[at:]
                for kind in ("exercises", "quiz")
            ),
            "ret",
            f"'{term}' is asked for in an exercise or a quiz",
            transient=not all(
                current(lid, kind) for lid in order[at:] for kind in ("exercises", "quiz")
            ),
        )

        # Spacing: met again on a later occasion. A lesson's own quiz does not count — it is
        # minutes after the prose, and a term still in working memory is not being recalled.
        later = [text for lid in order[at + 1 :] for text in learner_text[lid].values()]
        if capstone:
            later.append(capstone)
        if not later:
            # Nothing comes after it at all. The retrieval check still covers the term.
            continue
        report.check(
            any(mentions(forms, text) for text in later),
            "spc",
            f"'{term}' is met again after {first}",
            transient=not all(
                current(lid, kind)
                for lid in order[at + 1 :]
                for kind in ("content", "exercises", "quiz")
            ),
        )

    # A module that opens fresh vocabulary and touches none of the course's existing
    # vocabulary is a separate course sharing a folder. Checked on the module rather than
    # the lesson because within a module continuity is nearly automatic; across a module
    # boundary is where a course actually breaks in two.
    introduced_by: dict[str, list[dict]] = {}
    for entry in glossary["terms"]:
        introduced_by.setdefault(entry.get("first_used"), []).append(entry)
    for index, module in enumerate(curriculum["modules"][1:], start=1):
        prior = [
            entry
            for earlier in curriculum["modules"][:index]
            for lesson in earlier["lessons"]
            for entry in introduced_by.get(lesson["id"], [])
        ]
        if not prior:
            continue
        body = [
            text
            for lesson in module["lessons"]
            for text in learner_text.get(lesson["id"], {}).values()
        ]
        reused = sorted(
            {entry["term"] for entry in prior for text in body if mentions(term_forms(entry), text)}
        )
        report.check(
            bool(reused),
            "spc",
            f"module {module['id']} re-uses earlier terminology {reused[:3] or ''}",
            transient=not all(current(l["id"], "content") for l in module["lessons"]),
        )


def scan_parseable(root: str, report: Report) -> bool:
    """Report every YAML file in the course that will not load, not just the first.

    `load` raises on the first bad file, which aborts the whole course. One botched quiz
    then hides three more like it and every other check besides. Parsing the tree up front
    means a run reports all of them together.
    """
    ok = True
    for directory, _, files in os.walk(root):
        for name in sorted(files):
            if not name.endswith((".yaml", ".yml")):
                continue
            path = os.path.join(directory, name)
            try:
                load(path)
            except CourseFileError as exc:
                report.check(False, "yml", f"{exc.path} {exc.detail}")
                ok = False
    return ok


def validate_course(root: str, report: Report) -> None:
    print(f"\n{root}")

    if not scan_parseable(root, report):
        print("  NOTE  remaining checks skipped until every file above parses")
        return

    required = [
        "course.yaml",
        "audience.yaml",
        "curriculum.yaml",
        "outcomes.yaml",
        "glossary.yaml",
    ]
    if not report.check(
        os.path.isfile(os.path.join(root, "course.yaml")), "files", "course.yaml present"
    ):
        return

    course = load(os.path.join(root, "course.yaml"))

    # A course is built in stages, so an artefact may legitimately not exist yet. The
    # manifest is the authority: whatever it declares must be true on disk.
    absent = []
    for name in ("audience", "curriculum", "outcomes", "glossary"):
        entry = course.get("artefacts", {}).get(name, {})
        exists = os.path.isfile(os.path.join(root, entry.get("path", name + ".yaml")))
        declared_missing = entry.get("status") == "missing"
        report.check(
            exists != declared_missing,
            "files",
            f"{name} on disk agrees with manifest status '{entry.get('status')}'",
            transient=True,
        )
        if not exists:
            absent.append(name)

    if absent:
        for name in ("course.yaml",):
            report.check(
                load(os.path.join(root, name)).get("schema_version") == 1,
                "1",
                f"schema_version: 1 in {name}",
            )
        if "audience" not in absent:
            validate_audience(load(os.path.join(root, "audience.yaml")), report)
        print(f"  NOTE  course in progress, not yet generated: {absent}")
        return

    audience = load(os.path.join(root, "audience.yaml"))
    curriculum = load(os.path.join(root, "curriculum.yaml"))
    outcomes = load(os.path.join(root, "outcomes.yaml"))
    glossary = load(os.path.join(root, "glossary.yaml"))

    # A glossary with no `terms` key is a real defect — the merge never landed — but it must
    # not abort the run, or every later check (including manifest-vs-disk) goes unreported.
    report.check(
        isinstance(glossary.get("terms"), list),
        "glo",
        "glossary.yaml carries a terms list",
    )
    if not isinstance(glossary.get("terms"), list):
        glossary["terms"] = []

    # Assessment is checked separately from the four artefacts above: its absence skips the
    # assessment checks rather than reducing the whole course to a partial validation.
    assessment_entry = course.get("artefacts", {}).get("assessment", {})
    assessment_path = os.path.join(root, assessment_entry.get("path", "assessment.yaml"))
    assessment_status = assessment_entry.get("status", "missing")
    assessment_on_disk = os.path.isfile(assessment_path)
    report.check(
        assessment_on_disk != (assessment_status == "missing"),
        "files",
        f"assessment on disk agrees with manifest status '{assessment_status}'",
        transient=True,
    )

    # Same treatment for the capstone. A course without one is incomplete, not invalid.
    project_entry = course.get("artefacts", {}).get("project", {})
    project_path = os.path.join(root, project_entry.get("path", "project.yaml"))
    project_status = project_entry.get("status", "missing")
    project_on_disk = os.path.isfile(project_path)
    report.check(
        project_on_disk != (project_status == "missing"),
        "files",
        f"project on disk agrees with manifest status '{project_status}'",
        transient=True,
    )

    # --- invariant 1: schema_version -------------------------------------
    for name, doc in zip(required, [course, audience, curriculum, outcomes, glossary]):
        if name != "audience.yaml":  # covered by validate_audience
            report.check(doc.get("schema_version") == 1, "1", f"schema_version: 1 in {name}")

    manifest = {l["id"]: l for m in course["modules"] for l in m["lessons"]}
    plan_paths = {
        lid: os.path.join(root, l["plan"]["path"]) for lid, l in manifest.items()
    }
    # The lesson writer's own glossary file, beside the plan it was written from. Not
    # tracked separately in course.yaml: it shares the status of the lesson content,
    # because the same agent writes both in the same run.
    fragment_paths = {
        lid: re.sub(r"\.plan\.yaml$", ".glossary.yaml", path)
        for lid, path in plan_paths.items()
    }
    outcome_ids = {o["id"] for lp in outcomes["lessons"] for o in lp["outcomes"]}
    profile = audience["learner_profile"]

    for lid, path in plan_paths.items():
        if os.path.isfile(path):
            report.check(
                load(path).get("schema_version") == 1, "1", f"schema_version: 1 in {lid} plan"
            )

    # --- invariant 2: referential integrity ------------------------------
    report.check(
        all(lp["id"] in manifest for lp in outcomes["lessons"]),
        "2",
        "outcomes.yaml lesson ids exist in course.yaml",
    )
    report.check(
        all(t["first_used"] in manifest for t in glossary["terms"]),
        "2",
        "glossary first_used ids exist in course.yaml",
    )
    report.check(
        all(m["address_in"] in manifest for m in profile["common_misconceptions"] if m["address_in"]),
        "2",
        "audience address_in ids exist in course.yaml",
    )

    # --- invariant 3: curriculum matches the manifest --------------------
    cur_lessons = {l["id"]: l for m in curriculum["modules"] for l in m["lessons"]}
    report.check(
        set(cur_lessons) == set(manifest), "3", "curriculum lesson ids == course.yaml lesson ids"
    )
    report.check(
        all(cur_lessons[i]["title"] == manifest[i]["title"] for i in cur_lessons if i in manifest),
        "3",
        "curriculum lesson titles match course.yaml",
    )
    report.check(
        [m["id"] for m in curriculum["modules"]] == [m["id"] for m in course["modules"]],
        "3",
        "module ids and order match",
    )

    # --- id format -------------------------------------------------------
    for module in course["modules"]:
        report.check(re.fullmatch(r"m\d{2}", module["id"]) is not None, "id", f"module id format {module['id']}")
        for lesson in module["lessons"]:
            report.check(
                re.fullmatch(rf"{module['id']}-l\d{{2}}", lesson["id"]) is not None,
                "id",
                f"lesson id format {lesson['id']}",
            )
    for lp in outcomes["lessons"]:
        for o in lp["outcomes"]:
            report.check(
                re.fullmatch(rf"{lp['id']}-o\d+", o["id"]) is not None,
                "id",
                f"outcome id format {o['id']}",
            )

    # --- outcomes quality ------------------------------------------------
    bloom_verbs, banned_verbs = load_bloom_verbs()
    unknown_verbs: set[str] = set()
    for lp in outcomes["lessons"]:
        report.check(3 <= len(lp["outcomes"]) <= 5, "out", f"3-5 outcomes [{lp['id']}]")
        for o in lp["outcomes"]:
            report.check(o["bloom"] in BLOOM_LEVELS, "out", f"bloom level valid [{o['id']}]")
            verb = o["statement"].split()[0].lower()
            allowed = bloom_verbs.get(verb)
            report.check(verb not in banned_verbs, "out", f"outcome verb '{verb}' not banned [{o['id']}]")
            if allowed:
                report.check(
                    o["bloom"] in allowed,
                    "out",
                    f"verb '{verb}' is valid at {sorted(allowed)}, declared '{o['bloom']}' "
                    f"[{o['id']}]",
                )
            elif bloom_verbs and verb not in banned_verbs:
                unknown_verbs.add(verb)
            report.check(bool(o.get("evidence")), "out", f"evidence present [{o['id']}]")

    if unknown_verbs:
        print(
            f"  NOTE  verbs not in the Bloom tables, level unchecked: {sorted(unknown_verbs)}\n"
            f"        add them to {BLOOM_VERB_DATA} if they are sound"
        )

    # --- audience --------------------------------------------------------
    validate_audience(audience, report)

    # --- assessment ------------------------------------------------------
    if assessment_on_disk:
        validate_assessment(load(assessment_path), outcomes, audience, course, report)
    else:
        print("  NOTE  assessment.yaml not designed yet, assessment checks skipped")

    # --- capstone --------------------------------------------------------
    if project_on_disk:
        validate_project(load(project_path), curriculum, report)
    else:
        print("  NOTE  project.yaml not designed yet, capstone checks skipped")

    # --- glossary --------------------------------------------------------
    terms = [t["term"] for t in glossary["terms"]]
    report.check(sorted(terms) == terms, "glo", "glossary sorted alphabetically")
    report.check(len(set(terms)) == len(terms), "glo", "no duplicate glossary terms")

    # --- exercises and quizzes -------------------------------------------
    # Siblings of the lesson content: all three derive from the plan, none from each other.
    outcome_bloom = {o["id"]: o["bloom"] for lp in outcomes["lessons"] for o in lp["outcomes"]}
    for lid, lesson in manifest.items():
        lesson_outcomes = {
            o["id"] for lp in outcomes["lessons"] if lp["id"] == lid for o in lp["outcomes"]
        }
        for kind, validator in (("exercises", validate_exercises), ("quiz", validate_quiz)):
            entry = lesson.get(kind)
            if not report.check(
                isinstance(entry, dict) and "path" in entry,
                "files",
                f"{lid} manifest declares {kind}",
            ):
                continue
            path = os.path.join(root, entry["path"])
            on_disk = os.path.isfile(path)
            report.check(
                on_disk != (entry.get("status") == "missing"),
                "files",
                f"{lid} {kind} on disk agrees with manifest status '{entry.get('status')}'",
                transient=True,
            )
            if on_disk:
                validator(load(path), lid, lesson_outcomes, outcome_bloom, report)

    # --- plans -----------------------------------------------------------
    term_set = set(terms)
    earliest_use: dict[str, str] = {}
    introduced_by_plan: dict[str, list[str]] = {}
    introduced_here: dict[str, list[str]] = {}
    module_terms: dict[str, list[str]] = {}
    planned_lessons: set[str] = set()
    example_titles: dict[str, list[str]] = {}
    planned_diagrams: dict[str, list[str]] = {}
    for lid in manifest:
        path = plan_paths[lid]
        if not os.path.isfile(path):
            continue
        plan = load(path)
        lesson, secs = plan["lesson"], plan["sections"]
        declared = {o["id"] for lp in outcomes["lessons"] if lp["id"] == lid for o in lp["outcomes"]}
        covered = {o for s in secs for o in (s.get("covers_outcomes") or [])}

        report.check(set(lesson["outcomes"]) == declared, "2", f"lesson.outcomes == outcomes.yaml [{lid}]")
        report.check(covered <= outcome_ids, "2", f"covers_outcomes ids all exist [{lid}]")
        report.check(
            all(r in manifest for r in lesson["references_previous"]),
            "2",
            f"references_previous ids exist [{lid}]",
        )
        report.check(declared <= covered, "4", f"every outcome covered by a section [{lid}]")
        report.check(
            all(s.get("covers_outcomes") for s in secs if s["type"] not in OUTCOME_EXEMPT),
            "5",
            f"non-exempt sections cover an outcome [{lid}]",
        )
        report.check(
            all(t in term_set for t in lesson["terminology_introduced"]),
            "6",
            f"terminology_introduced all glossed [{lid}]",
            # The lesson writer creates glossary entries, so between a written plan and
            # its prose the terms legitimately do not exist yet.
            transient=manifest[lid]["content"]["status"] != "current",
        )
        report.check(
            all(s["type"] in SECTION_ORDER for s in secs), "sec", f"section types in vocabulary [{lid}]"
        )
        idx = [SECTION_ORDER.index(s["type"]) for s in secs if s["type"] in SECTION_ORDER]
        report.check(idx == sorted(idx), "sec", f"section order follows vocabulary [{lid}]")

        example_titles[lid] = validate_examples(secs, lid, declared, outcome_bloom, report)
        planned_diagrams[lid] = validate_diagrams(secs, lid, report)

        total = sum(s["estimated_minutes"] for s in secs)
        report.check(
            total == lesson["estimated_minutes"],
            "6",
            f"sections sum {total} == lesson minutes {lesson['estimated_minutes']} [{lid}]",
        )
        if lid in cur_lessons:
            report.check(
                lesson["estimated_minutes"] == cur_lessons[lid]["estimated_minutes"],
                "6",
                f"lesson minutes match curriculum [{lid}]",
            )
        for term in lesson["terminology_introduced"]:
            earliest_use.setdefault(term, lid)
            introduced_by_plan.setdefault(term, []).append(lid)
        introduced_here[lid] = list(lesson["terminology_introduced"])
        planned_lessons.add(lid)
        module_terms.setdefault(lid.split("-")[0], []).extend(
            lesson["terminology_introduced"]
        )

        # `continuity` is what the lesson writer would otherwise read the previous
        # lesson's prose for. It is optional, because a plan without it can still be
        # written -- just not at the same time as the lesson before it.
        continuity = lesson.get("continuity")
        if isinstance(continuity, dict):
            report.check(
                bool(str(continuity.get("example_domain") or "").strip()),
                "cnt",
                f"continuity.example_domain names a scenario [{lid}]",
            )
            report.check(
                isinstance(continuity.get("assumed_familiar"), list),
                "cnt",
                f"continuity.assumed_familiar is a list [{lid}]",
            )
        elif continuity is not None:
            report.check(False, "cnt", f"continuity is a mapping [{lid}]")

    # --- invariant 15: one plan owns each term ---------------------------
    # Two plans introducing the same term produce two fragments defining it, and the
    # merge cannot choose between them. Either definition might be the good one.
    for term, owners in sorted(introduced_by_plan.items()):
        report.check(
            len(owners) == 1,
            "15",
            f"'{term}' is introduced by one plan, not by {' and '.join(owners)}",
        )

    # --- invariant 16: glossary fragments --------------------------------
    # The lesson writer authors the terms it uses and may be running beside three other
    # writers, so it writes them beside its lesson rather than into the shared glossary.
    # A lesson written before fragments existed has none; the first_used check below still
    # covers it, and regenerating the lesson produces one.
    merged = {t["term"]: t for t in glossary["terms"]}
    for lid in manifest:
        fragment_path = fragment_paths[lid]
        if not os.path.isfile(fragment_path):
            continue
        fragment = load(fragment_path)
        entries = fragment.get("terms") or []
        report.check(
            fragment.get("schema_version") == 1,
            "1",
            f"schema_version: 1 in {lid} glossary fragment",
        )
        report.check(
            fragment.get("lesson") == lid,
            "16",
            f"glossary fragment names its own lesson [{lid}]",
        )
        fragment_terms = [t["term"] for t in entries]
        report.check(
            sorted(fragment_terms) == fragment_terms,
            "16",
            f"glossary fragment sorted alphabetically [{lid}]",
        )
        report.check(
            not any("first_used" in t for t in entries),
            "16",
            f"glossary fragment carries no first_used, the merge sets it [{lid}]",
        )
        if lid in introduced_here:
            report.check(
                sorted(set(fragment_terms)) == sorted(set(introduced_here[lid])),
                "16",
                f"glossary fragment == plan terminology_introduced [{lid}]",
            )
        for term in fragment_terms:
            entry = merged.get(term)
            report.check(
                entry is not None and entry.get("first_used") == lid,
                "16",
                f"'{term}' merged into glossary.yaml with first_used {lid}",
                # The orchestrator merges once the wave is in, so between a written
                # fragment and that merge this is legitimately false.
                transient=True,
            )

    for entry in glossary["terms"]:
        expected = earliest_use.get(entry["term"])
        if expected:
            report.check(
                entry["first_used"] == expected,
                "glo",
                f"first_used for '{entry['term']}' is earliest plan introducing it",
                # Only a lesson writer edits the glossary. If a term moves between plans,
                # this disagrees until the owning lesson's prose is rewritten.
                transient=manifest[expected]["content"]["status"] != "current",
            )

    # --- retrieval and spacing -------------------------------------------
    validate_spacing(root, manifest, glossary, curriculum, project_path, report)

    # --- invariant 6: pacing ---------------------------------------------
    for module in curriculum["modules"]:
        total = sum(l["estimated_minutes"] for l in module["lessons"])
        report.check(
            total == module["estimated_minutes"],
            "6",
            f"module {module['id']} lessons sum {total} == {module['estimated_minutes']}",
        )

        # The load rating is a claim about the module. Check it against what the plans
        # actually introduce, once they exist.
        band = LOAD_BANDS.get(module["cognitive_load"])
        if band is not None:
            introduced = module_terms.get(module["id"], [])
            complete = all(l["id"] in planned_lessons for l in module["lessons"])
            report.check(
                len(introduced) <= band,
                "6",
                f"module {module['id']} introduces {len(introduced)} terms, "
                f"'{module['cognitive_load']}' allows {band}"
                + ("" if complete else " (plans incomplete)"),
                # Until every lesson is planned the count is only a partial sum, so an
                # overshoot is real but an undershoot proves nothing.
                transient=not complete,
            )
    course_total = sum(m["estimated_minutes"] for m in curriculum["modules"])
    budget = parse_minutes(profile.get("time_available", ""))
    if budget:
        report.check(
            abs(course_total - budget) / budget <= TIME_TOLERANCE,
            "6",
            f"course total {course_total}min within {TIME_TOLERANCE:.0%} of {budget}min budget",
        )

    # --- invariant 7: dependency graphs ----------------------------------
    seen_modules: set[str] = set()
    seen_lessons: set[str] = set()
    for module in curriculum["modules"]:
        report.check(
            all(d in seen_modules for d in module["depends_on"]),
            "7",
            f"module {module['id']} depends_on earlier modules only",
        )
        seen_modules.add(module["id"])
        for lesson in module["lessons"]:
            report.check(
                all(d in seen_lessons for d in lesson["depends_on"]),
                "7",
                f"lesson {lesson['id']} depends_on earlier lessons only",
            )
            seen_lessons.add(lesson["id"])

    # --- invariant 8: paths resolve when current -------------------------
    for name, art in course["artefacts"].items():
        if art["status"] == "current":
            report.check(
                os.path.isfile(os.path.join(root, art["path"])), "8", f"{name} path resolves"
            )
    for lid, lesson in manifest.items():
        for kind in ("plan", "content", "exercises", "quiz"):
            entry = lesson.get(kind) or {}
            if entry.get("status") == "current":
                report.check(
                    os.path.isfile(os.path.join(root, entry["path"])),
                    "8",
                    f"{lid} {kind} path resolves",
                )

    # --- status lifecycle ------------------------------------------------
    statuses = {k: v["status"] for k, v in course["artefacts"].items()}
    for i, stage in enumerate(STAGE_ORDER[1:], start=1):
        upstream = STAGE_ORDER[i - 1]
        report.check(
            not (statuses.get(stage) == "current" and statuses.get(upstream) != "current"),
            "sts",
            f"{stage} not current while {upstream} is {statuses.get(upstream)}",
        )
    # The capstone branches off assessment rather than continuing the chain, so it gets its
    # own gate. Using .get with a default means deleting the key fails rather than opting out.
    report.check(
        not (
            statuses.get("project") == "current"
            and statuses.get("assessment", "missing") != "current"
        ),
        "sts",
        f"project not current while assessment is {statuses.get('assessment', 'missing')}",
    )
    for lid, lesson in manifest.items():
        # Assessment is the plan's immediate upstream. It chains back to outcomes through
        # the STAGE_ORDER check above, so this one gate covers both.
        report.check(
            not (
                lesson["plan"]["status"] == "current"
                and statuses.get("assessment", "missing") != "current"
            ),
            "sts",
            f"{lid} plan not current while assessment is "
            f"{statuses.get('assessment', 'missing')}",
        )
        report.check(
            not (lesson["content"]["status"] == "current" and lesson["plan"]["status"] != "current"),
            "sts",
            f"{lid} content not current while its plan is {lesson['plan']['status']}",
        )
        for kind in ("exercises", "quiz"):
            entry = lesson.get(kind) or {}
            report.check(
                not (entry.get("status") == "current" and lesson["plan"]["status"] != "current"),
                "sts",
                f"{lid} {kind} not current while its plan is {lesson['plan']['status']}",
            )

    # --- lesson content --------------------------------------------------
    ordered = list(manifest.items())
    for position, (lid, lesson) in enumerate(ordered):
        md_path = os.path.join(root, lesson["content"]["path"])
        if not os.path.isfile(md_path):
            continue
        with open(md_path, encoding="utf-8") as handle:
            markdown = handle.read()
        plan = load(plan_paths[lid]) if os.path.isfile(plan_paths[lid]) else None

        h1 = re.findall(r"^# (.+)$", markdown, re.M)
        report.check(
            len(h1) == 1 and h1[0] == lesson["title"], "md", f"one H1 matching title [{lid}]"
        )
        report.check(OUTCOMES_PREAMBLE in markdown, "md", f"outcomes preamble present [{lid}]")

        header = markdown.split("## ")[0]
        declared = [
            o["statement"] for lp in outcomes["lessons"] if lp["id"] == lid for o in lp["outcomes"]
        ]
        # Prose marked `stale` has not yet been regenerated from the current outcomes and
        # plan, so every comparison against them is legitimately false until it is.
        outdated = manifest[lid]["content"]["status"] != "current"
        report.check(
            all(f"- {s}" in header for s in declared),
            "md",
            f"outcome statements verbatim after title [{lid}]",
            transient=outdated,
        )

        if plan:
            h2 = re.findall(r"^## ", markdown, re.M)
            report.check(
                len(h2) == len(plan["sections"]),
                "md",
                f"{len(h2)} H2 sections == {len(plan['sections'])} plan sections [{lid}]",
                transient=outdated,
            )
            is_last = position == len(ordered) - 1
            has_next = any(s["type"] == "next_lesson" for s in plan["sections"])
            report.check(
                has_next != is_last,
                "md",
                f"next_lesson section iff not final lesson [{lid}]",
                transient=outdated,
            )
            # Examples are typed in the plan because they cannot be their own artefact.
            # The heading is what stops the type being a claim the prose never honours:
            # a plan may say `contrasting`, but two cases have to show up in the text.
            wanted = example_titles.get(lid, [])
            h3 = re.findall(r"^### (.+)$", markdown, re.M)
            report.check(
                len(h3) == len(wanted),
                "md",
                f"{len(h3)} H3 headings == {len(wanted)} planned examples [{lid}]",
                transient=outdated,
            )
            for title in wanted:
                report.check(
                    title in h3,
                    "md",
                    f"example heading '{title}' present [{lid}]",
                    transient=outdated,
                )
            for ref in plan["lesson"]["references_previous"]:
                title = manifest[ref]["title"]
                report.check(
                    ref in markdown and title in markdown,
                    "md",
                    f"prose references {ref} by title and id [{lid}]",
                )

        report.check(
            not re.search(r"^#{4,} ", markdown, re.M), "md", f"no heading level skips [{lid}]"
        )
        report.check(
            all(tag.strip() for tag in opening_fences(markdown)),
            "md",
            f"every opening code fence has a language tag [{lid}]",
        )

        # --- diagrams ----------------------------------------------------
        # A diagram is only worth its space if it can be read. The two ways a generated
        # one becomes unreadable are a label long enough to shove its neighbours apart,
        # and more nodes than the automatic layout can place.
        blocks = MERMAID_BLOCK.findall(markdown)
        planned = planned_diagrams.get(lid, [])
        if plan:
            report.check(
                len(blocks) == len(planned),
                "dgm",
                f"{len(blocks)} mermaid blocks == {len(planned)} planned diagrams [{lid}]",
                transient=outdated,
            )
        for index, block in enumerate(blocks):
            where = f"diagram {index + 1} [{lid}]"
            statements = diagram_statements(block)
            opening = statements[0] if statements else ""
            report.check(
                "accTitle:" in block and "accDescr" in block,
                "dgm",
                f"{where} declares accTitle and accDescr",
            )
            if index < len(planned):
                keywords = DIAGRAM_KEYWORDS.get(planned[index], ())
                report.check(
                    any(opening.startswith(k) for k in keywords),
                    "dgm",
                    f"{where} opens with the keyword for planned kind '{planned[index]}'",
                    transient=outdated,
                )
            nodes, edges, messages = diagram_labels(
                statements, opening.startswith("sequenceDiagram")
            )
            for text in nodes + messages:
                report.check(
                    label_width(text) <= MAX_DIAGRAM_LABEL_CHARS,
                    "dgm",
                    f"{where} label '{text}' is {label_width(text)} chars, "
                    f"over {MAX_DIAGRAM_LABEL_CHARS}",
                )
            for text in edges:
                report.check(
                    label_width(text) <= MAX_DIAGRAM_EDGE_LABEL_CHARS,
                    "dgm",
                    f"{where} edge label '{text}' is {label_width(text)} chars, "
                    f"over {MAX_DIAGRAM_EDGE_LABEL_CHARS}",
                )
            declared_nodes = len(set(nodes)) + sum(
                1 for s in statements if s.startswith(("participant ", "actor "))
            )
            report.check(
                declared_nodes <= MAX_DIAGRAM_NODES,
                "dgm",
                f"{where} declares {declared_nodes} nodes, over {MAX_DIAGRAM_NODES}",
            )

        report.check(not EMOJI.search(markdown), "md", f"no emojis [{lid}]")
        report.check(
            not re.search(r"!\[\s*\]\(", markdown), "md", f"every image has alt text [{lid}]"
        )

        body = re.sub(r"```.*?```", "", markdown, flags=re.S)
        found = set(BANNED_PROSE.findall(body))
        report.check(not found, "md", f"no banned filler words {found or ''} [{lid}]")

        sents = sentences(prose_of(markdown))
        if sents:
            average = sum(len(s.split()) for s in sents) / len(sents)
            longest = max(sents, key=lambda s: len(s.split()))
            report.check(average < 20, "md", f"average sentence {average:.1f} words < 20 [{lid}]")
            report.check(
                len(longest.split()) <= 30,
                "md",
                f"longest sentence {len(longest.split())} words <= 30 [{lid}]",
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate course state files.")
    parser.add_argument("paths", nargs="*", help="course directories (default: courses/*)")
    parser.add_argument("-v", "--verbose", action="store_true", help="print passing checks too")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="treat transient checks as failures; use at the end of a run, not per write",
    )
    args = parser.parse_args()

    roots = args.paths
    if not roots:
        if not os.path.isdir("courses"):
            sys.stderr.write("No courses/ directory here. Pass a course path explicitly.\n")
            return 2
        roots = sorted(
            os.path.join("courses", d)
            for d in os.listdir("courses")
            if os.path.isdir(os.path.join("courses", d))
        )
    if not roots:
        sys.stderr.write("No courses found.\n")
        return 2

    report = Report(args.verbose, args.strict)
    for root in roots:
        root = root.rstrip("/")
        report.scope = os.path.basename(root) if len(roots) > 1 else ""
        try:
            validate_course(root, report)
        except CourseFileError as exc:
            report.check(False, "yml", f"{exc.path} {exc.detail}")
        except Exception as exc:  # noqa: BLE001
            # A traceback is the one output this script must never produce. It runs from a
            # PostToolUse hook, where an agent sees the exit code and the text, so a crash
            # reads as "something is wrong with your edit" and stops the other courses being
            # checked at all. Anything unhandled is reported as a failure against the course
            # that caused it, and the run continues.
            report.check(
                False, "err",
                f"the validator stopped on {root}: {type(exc).__name__}: {exc}",
            )

    print()
    if report.failures:
        print(f"{len(report.failures)} FAILED, {report.passed} passed")
        return 1
    if report.warnings:
        print(
            f"ALL {report.passed} CHECKS PASSED, {len(report.warnings)} warning(s).\n"
            "Warnings are states that are valid midway through a write procedure. "
            "If your run is finished, they are real defects — re-run with --strict."
        )
        return 0
    print(f"ALL {report.passed} CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
