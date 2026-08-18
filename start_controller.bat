@echo off
REM ============================================================
REM  IELTS 背单词 桌面控制悬浮条 启动器
REM  双击本文件即可在桌面打开控制窗口(右上角显示当前单词+按钮)
REM ============================================================
setlocal

REM 确保 Tk 能正常工作(某些Python安装需要)
if not defined TCL_LIBRARY set "TCL_LIBRARY=C:\Python314\tcl\tcl8.6"
if not defined TK_LIBRARY  set "TK_LIBRARY=C:\Python314\tcl\tk8.6"

cd /d "D:\背单词神器"
start "IELTS背单词" python controller.py

endlocal