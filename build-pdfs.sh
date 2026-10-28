#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -n "${PYTHON:-}" ]; then
    exec "$PYTHON" diagrams/build.py "$@"
fi
venv=.build/pdf-venv
if [ ! -x "$venv/bin/python" ]; then
    python3 -m venv "$venv"
fi
if ! "$venv/bin/python" -c 'import reportlab, pypdf' >/dev/null 2>&1; then
    "$venv/bin/python" -m pip install -r diagrams/requirements.txt
fi
exec "$venv/bin/python" diagrams/build.py "$@"
