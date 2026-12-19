@echo off
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m dashboard --open
) else (
  py -3 -m dashboard --open
)
if errorlevel 1 pause
