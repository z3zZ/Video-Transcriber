@echo off
setlocal
title Video Transcriber
cd /d "%~dp0"

rem ---- Find Python ---------------------------------------------------------
set "PY="
rem Run each candidate instead of just looking for it: Windows ships a "python" stub that
rem only opens the Microsoft Store.
py -3 -c "" >nul 2>&1 && set "PY=py -3"
if not defined PY ( python -c "" >nul 2>&1 && set "PY=python" )
rem Python installed moments ago (e.g. by the setup wizard) is not on this window's PATH yet.
if not defined PY (
  for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do if exist "%%D\python.exe" set PY="%%D\python.exe"
)
if not defined PY (
  echo Python 3.10+ is required. Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during setup.
  pause
  exit /b 1
)

rem ---- First run: create the virtual environment and install dependencies ---
if not exist ".venv\Scripts\python.exe" (
  echo Setting up for the first time. This takes a few minutes...
  %PY% -m venv .venv || goto :fail
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :fail
  copy /y requirements.txt ".venv\requirements.installed" >nul
  where nvidia-smi >nul 2>&1 && (
    echo NVIDIA GPU detected, installing GPU acceleration libraries...
    ".venv\Scripts\python.exe" -m pip install -r requirements-gpu.txt
  )
  echo.
  echo Setup complete.
)

rem ---- After an update: install any dependencies that were added -----------
fc /b requirements.txt ".venv\requirements.installed" >nul 2>&1
if errorlevel 1 (
  echo Updating dependencies...
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :depfail
  copy /y requirements.txt ".venv\requirements.installed" >nul
)

".venv\Scripts\python.exe" -m transcriber %*
if errorlevel 1 pause
exit /b

:depfail
echo.
echo Could not update the dependencies. Check your internet connection and try again.
pause
exit /b 1

:fail
echo.
echo Setup failed. See the messages above.
rmdir /s /q .venv 2>nul
pause
exit /b 1
