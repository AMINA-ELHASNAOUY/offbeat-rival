@echo off
rem Double-click to play OFFBEAT: RIVAL on Windows (first run installs Pygame Zero, ~1 minute).
cd /d "%~dp0"
if not exist .venv (
  echo First run: setting up, about a minute...
  python -m venv .venv
)
call .venv\Scripts\activate.bat
python -c "import pgzero" 2>nul || pip install --quiet pgzero
python main.py
pause
