@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo Python پيدا نشد. ابتدا Python 3.11 نسخه 64 بيتي را نصب کنيد.
    echo هنگام نصب، گزينه Add Python to PATH را فعال کنيد.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo در حال ساخت محيط برنامه...
    py -3.11 -m venv .venv
    if errorlevel 1 (
        echo ساخت محيط ناموفق بود. لطفاً Python 3.11 نسخه 64 بيتي را نصب کنيد.
        pause
        exit /b 1
    )
)

echo در حال نصب يا به‌روزرساني پيش‌نيازها...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo نصب پيش‌نيازها ناموفق بود. اتصال اينترنت را بررسي کنيد.
    pause
    exit /b 1
)

echo در حال اجراي دستيار...
".venv\Scripts\python.exe" app\main.py
if errorlevel 1 (
    echo.
    echo برنامه با خطا بسته شد.
    pause
)
endlocal
