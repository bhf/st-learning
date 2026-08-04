#!/usr/bin/env bash
# Set up the local environment for course-state validation.
#
# Creates .venv and installs the dependencies the validator needs. The validation
# hook looks for .venv/bin/python automatically, so once this has run, validation
# happens on every edit with no further setup.
#
# Usage:
#   ./scripts/setup.sh            # create or reuse .venv, install dependencies
#   ./scripts/setup.sh --force    # delete and recreate .venv first
#
# On Windows, run the equivalent steps in PowerShell:
#   python -m venv .venv
#   .venv\Scripts\pip install -r requirements.txt

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

VENV=".venv"
MIN_MINOR=9

if [[ "${1:-}" == "--force" ]]; then
    echo "Removing existing $VENV"
    rm -rf "$VENV"
elif [[ -n "${1:-}" ]]; then
    echo "Unknown option: $1" >&2
    echo "Usage: $0 [--force]" >&2
    exit 2
fi

# --- locate a suitable interpreter ---------------------------------------
PYTHON=""
for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
        if "$candidate" -c "import sys; sys.exit(0 if sys.version_info >= (3, $MIN_MINOR) else 1)"; then
            PYTHON="$candidate"
            break
        fi
    fi
done

if [[ -z "$PYTHON" ]]; then
    echo "Error: Python 3.$MIN_MINOR or newer is required but was not found." >&2
    echo "Install it, make sure it is on your PATH, then run this script again." >&2
    exit 1
fi

echo "Using $("$PYTHON" --version) from $(command -v "$PYTHON")"

# --- create the virtual environment --------------------------------------
if [[ -d "$VENV" ]]; then
    echo "Reusing existing $VENV"
else
    echo "Creating $VENV"
    if ! "$PYTHON" -m venv "$VENV"; then
        echo "Error: could not create the virtual environment." >&2
        echo "On Debian and Ubuntu you may need: sudo apt install python3-venv" >&2
        exit 1
    fi
fi

VENV_PYTHON="$VENV/bin/python"
[[ -x "$VENV_PYTHON" ]] || VENV_PYTHON="$VENV/Scripts/python.exe"

if [[ ! -x "$VENV_PYTHON" ]]; then
    echo "Error: no interpreter found inside $VENV. Try ./scripts/setup.sh --force" >&2
    exit 1
fi

# --- install dependencies -------------------------------------------------
echo "Installing dependencies from requirements.txt"
"$VENV_PYTHON" -m pip install --quiet --upgrade pip
"$VENV_PYTHON" -m pip install --quiet -r requirements.txt

# --- verify ---------------------------------------------------------------
echo
echo "Verifying the validator runs"
VALIDATOR=".github/skills/course-state/scripts/validate.py"

if [[ ! -f "$VALIDATOR" ]]; then
    echo "Warning: $VALIDATOR not found. Dependencies are installed regardless." >&2
    exit 0
fi

if [[ ! -d courses ]]; then
    "$VENV_PYTHON" -c "import yaml; print('PyYAML', yaml.__version__, 'ready')"
    echo
    echo "Setup complete. No courses/ directory yet, so there is nothing to validate."
    exit 0
fi

if "$VENV_PYTHON" "$VALIDATOR"; then
    echo
    echo "Setup complete. Validation now runs automatically on every edit."
else
    echo
    echo "Setup complete, but the existing course state has validation failures." >&2
    echo "Fix the failures listed above." >&2
    exit 1
fi
