@echo off
title AirMotion AI - Setup
echo.
echo  ============================================
echo    AirMotion AI - Setup
echo  ============================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found. Install Python 3.10+ from python.org
    pause
    exit /b 1
)

:: Display Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYVER=%%i
echo  [OK] Python %PYVER% detected

:: Create virtual environment
if not exist "venv" (
    echo  [..] Creating virtual environment...
    python -m venv venv
    echo  [OK] Virtual environment created
) else (
    echo  [OK] Virtual environment already exists
)

:: Activate and install
echo  [..] Installing dependencies...
call venv\Scripts\activate.bat
pip install --upgrade pip >nul 2>&1
pip install -r requirements.txt
echo.

if errorlevel 1 (
    echo  [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

echo  ============================================
echo    Setup Complete!
echo    Run 'run.bat' to start AirMotion AI
echo  ============================================
echo.
pause
