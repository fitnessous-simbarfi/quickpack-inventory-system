@echo off
title Quickpack Inventory System
echo ============================================================
echo   Starting Quickpack Inventory System...
echo ============================================================
echo.

REM Move to the project folder
cd /d "%~dp0"

REM ── Check Python ─────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM ── Activate virtual environment if present ───────────────────
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo Virtual environment activated.
) else (
    echo WARNING: No virtual environment found. Run setup.bat first.
    echo Falling back to system Python...
)

REM ── Check that required packages are installed ────────────────
python -c "import flask, flask_sqlalchemy, flask_wtf, flask_limiter, waitress" >nul 2>&1
if errorlevel 1 (
    echo ERROR: One or more required packages are missing.
    echo Please run setup.bat to install dependencies.
    pause
    exit /b 1
)

REM ── Start the server ─────────────────────────────────────────
echo.
python wsgi.py

REM ── If the server stops, pause so errors are visible ─────────
echo.
echo Server has stopped.
pause
