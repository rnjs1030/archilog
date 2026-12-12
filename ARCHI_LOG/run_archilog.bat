@echo off
cd /d "%~dp0"
echo ==== ARCHI.LOG ====
where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python is not installed or not in PATH.
  echo Install from https://www.python.org/downloads/ and check "Add python.exe to PATH".
  pause
  exit /b
)
echo [1/2] Installing libraries... (first time only, 1-3 min)
python -m pip install -r requirements.txt
echo [2/2] Starting ARCHI.LOG... browser will open. Close this window to stop.
python -m streamlit run app.py
pause
