@echo off
setlocal
set "ROOT=%~dp0"
cd /d "%ROOT%"
where py >nul 2>nul
if not errorlevel 1 (
  py "%ROOT%launch_recovery_pilot.py" %*
) else (
  python "%ROOT%launch_recovery_pilot.py" %*
)
if errorlevel 1 (
  echo.
  echo Python was not been found or the launcher failed. Please install Python 3.10+ and try again.
  pause
  exit /b %errorlevel%
)
echo.
echo Recovery engine completed.
pause
