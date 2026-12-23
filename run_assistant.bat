@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo محيط پایتون پیدا نشد.
    echo ابتدا راهنمای docs\windows-setup.md را اجرا کنید.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" app\main.py
if errorlevel 1 (
    echo.
    echo اجرای برنامه با خطا روبه‌رو شد.
    pause
)
