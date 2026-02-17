@echo off
title Quickpack Inventory System
echo ============================================================
echo   Starting Quickpack Inventory System...
echo ============================================================
echo.

REM Change to the app directory (where this .bat file lives)
cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    echo Please install Python 3.12 from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Start the production server
python wsgi.py

REM If the server stops, pause so the user can see any error
echo.
echo Server has stopped.
pause
