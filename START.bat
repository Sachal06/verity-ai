@echo off
rem Double-click to run Verity AI. Installs dependencies and trains the model on first run.
title Verity AI
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.12 from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during setup, then run this file again.
  pause
  exit /b 1
)

echo Installing requirements (first run can take a minute)...
python -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo Could not install the requirements. Check your internet connection and try again.
  pause
  exit /b 1
)

if not exist verity_data\model\model.joblib (
  echo Training the model, this takes about 10 seconds...
  python -W ignore -m verity train
)

echo Starting Verity AI at http://localhost:8000  (close this window to stop it)
start "" cmd /c "timeout /t 4 /nobreak >nul & start http://localhost:8000"
python -W ignore -m verity serve
pause