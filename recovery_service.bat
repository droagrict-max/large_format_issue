@echo off
setlocal
set "ROOT=%~dp0"
cd /d "%ROOT%"
where py >nul 2>nul
if not errorlevel 1 (
  py -m backend.print_recovery.service --manifest example_manifest.json --state-file recovery_state.json --journal-file recovery_journal.json --heartbeat-file recovery_heartbeat.json
) else (
  python -m backend.print_recovery.service --manifest example_manifest.json --state-file recovery_state.json --journal-file recovery_journal.json --heartbeat-file recovery_heartbeat.json
)
if errorlevel 1 (
  echo.
  echo Service launch failed. Ensure Python 3.10+ is installed.
  pause
  exit /b %errorlevel%
)
echo.
echo Recovery service started.
pause