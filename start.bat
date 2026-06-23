@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo Checking dependencies...
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo Failed to install dependencies!
    pause
    exit /b 1
)

echo Starting AI Dou Di Zhu...
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8080 --reload
pause
