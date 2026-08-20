@echo off
REM ============================================================
REM  IELTS word wallpaper controller launcher (ASCII-safe)
REM  Double-click this file to open the desktop control window.
REM  Equivalent to run_controller.cmd; kept for old habits.
REM ============================================================
setlocal

if not defined TCL_LIBRARY set "TCL_LIBRARY=C:\Python314\tcl\tcl8.6"
if not defined TK_LIBRARY  set "TK_LIBRARY=C:\Python314\tcl\tk8.6"

cd /d "%~dp0"
start "" pythonw controller.py

endlocal
