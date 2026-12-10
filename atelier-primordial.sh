#!/bin/sh
# Atelier primordial (macOS, Linux): prepares Python the first time, then opens the launcher.
# With a word, opens one window or task directly: ./atelier-primordial.sh vivant, ./atelier-primordial.sh essai (README).
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 12))' || { echo "Python 3.12 or later is needed."; exit 1; }
  python3 -m venv .venv && .venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt || exit 1
fi
exec .venv/bin/python -m primordial "$@"
