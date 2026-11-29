@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3 tools\bootstrap.py %*
    if errorlevel 1 pause
    exit /b
)
where python >nul 2>nul
if not errorlevel 1 (
    python tools\bootstrap.py %*
    if errorlevel 1 pause
    exit /b
)
echo Chưa tìm thấy Python. Hãy cài Python 3.13 từ https://www.python.org/downloads/ và chọn Add Python to PATH.
pause
exit /b 1
