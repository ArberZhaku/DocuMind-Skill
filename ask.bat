
@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo DocuMind is not installed.
    echo Please run setup.bat first.
    pause
    exit /b 1
)

echo.
echo ========================================
echo          DOCUMIND AI ASSISTANT
echo ========================================
echo.

set /p QUESTION="Ask a question about your documents: "

if "%QUESTION%"=="" (
    echo Please enter a question.
    pause
    exit /b 1
)

echo.
.venv\Scripts\python.exe scripts\ask.py --query "%QUESTION%"

echo.
pause
