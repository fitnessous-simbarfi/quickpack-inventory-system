@echo off
title Quickpack — First-Time Setup
echo ============================================================
echo   Quickpack Inventory System — Setup
echo ============================================================
echo.

REM Move to the project folder
cd /d "%~dp0"

REM ── 1. Check Python ──────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    echo Download it from https://www.python.org/downloads/
    echo Make sure to tick "Add Python to PATH" during install.
    pause
    exit /b 1
)
echo [1/4] Python found.

REM ── 2. Create virtual environment ────────────────────────────
if not exist "venv\Scripts\activate.bat" (
    echo [2/4] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [2/4] Virtual environment already exists — skipping.
)

REM ── 3. Install / upgrade dependencies ────────────────────────
echo [3/4] Installing dependencies...
call venv\Scripts\activate.bat
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: pip install failed. Check requirements.txt and your internet connection.
    pause
    exit /b 1
)
echo       Dependencies installed.

REM ── 4. Initialise / migrate the database ─────────────────────
echo [4/4] Initialising database...
if not exist "migrations" (
    flask db init
)
flask db upgrade
if errorlevel 1 (
    echo WARNING: flask db upgrade reported an error.
    echo If the database already exists this may be harmless — check above.
)

echo.
echo ============================================================
echo   Setup complete!
echo   Run start_server.bat to launch the app.
echo ============================================================
echo.
pause
