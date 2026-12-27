
@echo off
title DocuMind Setup
cd /d "%~dp0"

echo ========================================
echo       DOCUMIND - INSTALLATION
echo ========================================
echo.

echo [1/5] Checking Python...

where python >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed.
    pause
    exit /b 1
)

python -m venv .venv
if errorlevel 1 (
    echo ERROR: Could not create virtual environment.
    pause
    exit /b 1
)

echo.
echo [2/5] Checking Ollama...

where ollama >nul 2>&1
if errorlevel 1 (
    echo ERROR: Install Ollama from https://ollama.com/download
    pause
    exit /b 1
)

echo.
echo [3/5] Installing dependencies...

.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt

if errorlevel 1 (
    echo ERROR: Dependency installation failed.
    pause
    exit /b 1
)

echo.
echo [4/5] Downloading AI models...

ollama pull nomic-embed-text
if errorlevel 1 (
    echo ERROR: Embedding model download failed.
    pause
    exit /b 1
)

ollama pull qwen2.5:3b
if errorlevel 1 (
    echo ERROR: Chat model download failed.
    pause
    exit /b 1
)

echo.
echo [5/5] Checking the installation...
.venv\Scripts\python.exe scripts\check.py
if errorlevel 1 (
    echo ERROR: Installation check failed.
    pause
    exit /b 1
)

echo.
echo ========================================
echo       INSTALLATION COMPLETE!
echo ========================================
echo.
echo Run DocuMind using .venv\Scripts\python.exe
echo.
pause
