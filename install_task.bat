@echo off
REM ============================================================
REM  安装"每小时自动换壁纸学单词"计划任务
REM ============================================================
setlocal
set "DIR=D:\背单词神器"
set "PY=python"

REM 删掉旧任务(如有)
schtasks /Delete /TN "IELTSWallpaper" /F >nul 2>&1

REM 创建任务：每小时运行一次
schtasks /Create /TN "IELTSWallpaper" /TR "\"%PY%\" \"%DIR%\wallpaper.py\"" /SC HOURLY /ST 00:00 /F

if %errorlevel%==0 (
    echo.
    echo [OK] 任务创建成功！将每小时自动更换壁纸。
    echo      可手动测试：  schtasks /Run /TN IELTSWallpaper
    echo      查看任务：    schtasks /Query /TN IELTSWallpaper
) else (
    echo.
    echo [WARN] 创建失败。请改用"任务计划程序"图形界面手动添加，
    echo        程序设为 python，参数为 %DIR%\wallpaper.py，触发器为每小时。
)
endlocal