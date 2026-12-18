@echo off
REM Double-click to open the laptop version of IPECS - no VS Code needed.
REM It starts IPECS in the background (minimised window) and opens it in your browser.
REM To stop IPECS, close the minimised "IPECS server" window in the taskbar.
cd /d "%~dp0"
set PY=python
if exist ".venv\Scripts\python.exe" set PY=.venv\Scripts\python.exe
if exist "venv\Scripts\python.exe" set PY=venv\Scripts\python.exe
start "IPECS server" /min %PY% -m streamlit run app.py --server.headless true --server.port 8501 --browser.gatherUsageStats false
timeout /t 6 /nobreak >nul
start "" http://localhost:8501
