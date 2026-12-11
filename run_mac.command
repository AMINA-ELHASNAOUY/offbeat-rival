#!/bin/bash
# Double-click to play OFFBEAT: RIVAL on macOS (first run installs what it needs, ~1 minute).
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "First run: setting up (about a minute)..."
  python3 -m venv .venv || { echo "Python 3 is needed: https://www.python.org/downloads/"; read -r; exit 1; }
fi
source .venv/bin/activate
# pygame-ce = community edition of pygame: same code, and it supports the newest Python versions
# (the regular pygame build for Python 3.14 on macOS ships without sound).
if ! python -c "import pygame.mixer, pgzero, numpy" 2>/dev/null; then
  pip uninstall -y pygame >/dev/null 2>&1
  pip install --quiet pygame-ce numpy
  pip install --quiet --no-deps pgzero
fi
python main.py
