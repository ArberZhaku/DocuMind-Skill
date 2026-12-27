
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
echo       DOCUMIND - IMPORT DOCUMENTS
echo ========================================
echo.
echo Enter the full path to a document or folder.
echo Example: C:\Users\YourName\Documents
echo.

set /p INPUT_PATH="Document path: "

if "%INPUT_PATH%"=="" (
    echo No path entered.
    pause
    exit /b 1
)

echo.
.venv\Scripts\python.exe scripts\ingest.py --input "%INPUT_PATH%"

echo.
pause
