@echo off
REM Opens IPECS in its own window straight from the source code (no build needed). Uses the project's data folder.
cd /d "%~dp0\.."
call .venv\Scripts\activate.bat
python -m pip install -q -r desktop\requirements-desktop.txt
start "" pythonw desktop\ipecs_desktop.py
