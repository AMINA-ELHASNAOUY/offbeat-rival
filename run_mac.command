#!/bin/bash
# Double-click to play OFFBEAT: RIVAL on macOS (first run installs Pygame Zero, ~1 minute).
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "First run: setting up (about a minute)..."
  python3 -m venv .venv || { echo "Python 3 is needed: https://www.python.org/downloads/"; read -r; exit 1; }
fi
source .venv/bin/activate
python -c "import pgzero" 2>/dev/null || pip install --quiet pgzero
python main.py
