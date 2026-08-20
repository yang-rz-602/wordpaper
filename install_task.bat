@echo off
REM ============================================================
REM  Install hourly task: auto-change vocabulary wallpaper
REM  (ASCII-safe; double-click to run, no admin required)
REM ============================================================
setlocal
REM %~dp0 = directory of this script (with trailing backslash)
set "DIR=%~dp0"
set "PY=python"

REM Remove old task if any
schtasks /Delete /TN "IELTSWallpaper" /F >nul 2>&1

REM Create task: run wallpaper.py every hour
schtasks /Create /TN "IELTSWallpaper" /TR "\"%PY%\" \"%DIR%wallpaper.py\"" /SC HOURLY /ST 00:00 /F

if %errorlevel%==0 (
    echo.
    echo [OK] Task created: wallpaper changes every hour.
    echo      Test manually:  schtasks /Run /TN IELTSWallpaper
    echo      Query task:     schtasks /Query /TN IELTSWallpaper
) else (
    echo.
    echo [WARN] Failed. Add it manually in Task Scheduler:
    echo        Program: python   Argument: %DIR%wallpaper.py   Trigger: hourly.
)
endlocal
