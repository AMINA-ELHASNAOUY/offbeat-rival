@echo off
rem Double-click to play OFFBEAT: RIVAL on Windows (first run installs what it needs, ~1 minute).
cd /d "%~dp0"
if not exist .venv (
  echo First run: setting up, about a minute...
  python -m venv .venv
)
call .venv\Scripts\activate.bat
python -c "import pygame.mixer, pgzero, numpy" 2>nul || (
  pip uninstall -y pygame >nul 2>&1
  pip install --quiet pygame-ce numpy
  pip install --quiet --no-deps pgzero
)
python main.py
pause
