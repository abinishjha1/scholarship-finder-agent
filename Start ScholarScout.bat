@echo off
cd /d "%~dp0"
where uv >nul 2>&1
if errorlevel 1 (
  echo Install uv from https://docs.astral.sh/uv/ and restart this launcher.
  pause
  exit /b 1
)
uv run --locked python app.py
if errorlevel 1 pause
