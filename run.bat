@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\launch.ps1" %*
if errorlevel 1 (
    echo Chưa mở được LimitLock. Xem thông báo phía trên rồi chạy lại.
    pause
    exit /b 1
)
exit /b 0
