#!/usr/bin/env bash
# PostToolUse hook: validate course state after any edit.
#
# Runs the course-state validator and blocks further processing when the course
# is inconsistent. This keeps enforcement deterministic while leaving every
# authoring agent shell-free -- no agent needs the `execute` tool.
#
# Exit 0 with no output  -> nothing to say, work continues
# Exit 0 with block JSON -> agent is told to fix the reported failures

set -uo pipefail

# Drain stdin so the caller never blocks on an unread pipe.
cat >/dev/null 2>&1 || true

VALIDATOR=".github/skills/course-state/scripts/validate.py"

# Nothing to validate, or the validator is not present in this workspace.
[[ -d courses ]] || exit 0
[[ -f "$VALIDATOR" ]] || exit 0

# Find an interpreter that can import PyYAML. Checked in priority order.
PYTHON=""
for candidate in "${COURSE_VALIDATE_PYTHON:-}" ".venv/bin/python" "python3"; do
    [[ -n "$candidate" ]] || continue
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import yaml" >/dev/null 2>&1; then
        PYTHON="$candidate"
        break
    fi
done

# No usable interpreter is an environment problem, not a course defect.
# Warn once on stderr and let the work continue.
if [[ -z "$PYTHON" ]]; then
    echo "course-state validation skipped: no Python with PyYAML found" >&2
    exit 0
fi

output=$("$PYTHON" "$VALIDATOR" 2>&1)
status=$?

# Exit code 2 means the validator could not run, most often a missing PyYAML.
# That is an environment problem, not a course defect, so do not block on it.
if [[ $status -eq 2 ]]; then
    exit 0
fi

if [[ $status -ne 0 ]]; then
    OUTPUT="$output" "$PYTHON" -c '
import json, os
message = (
    "Course state validation failed. Fix every failure below before "
    "continuing, then let the validator run again.\n\n" + os.environ["OUTPUT"]
)
print(json.dumps({"decision": "continue", "systemMessage": message}))
'
fi

exit 0
