@echo off
REM Double-click to run. First run creates a local environment and installs PyMuPDF.
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% --version >nul 2>nul || (
  echo Python 3 is not installed. Get it from https://www.python.org/downloads/
  echo During install, tick "Add python.exe to PATH".
  pause & exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo First run: setting up, one time only...
  %PY% -m venv .venv || (pause & exit /b 1)
  ".venv\Scripts\python.exe" -m pip install -q --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || (pause & exit /b 1)
)
".venv\Scripts\python.exe" pdf2img.py %*
