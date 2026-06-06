@echo off
:: ─────────────────────────────────────────────────────────────────────────────
:: SoundSplit — one-shot setup & launch script (Windows)
:: ─────────────────────────────────────────────────────────────────────────────

echo.
echo   +-----------------------------------------+
echo   ^|        SoundSplit  *  Setup             ^|
echo   +-----------------------------------------+
echo.

:: 1. Python check
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Download from https://python.org
    pause
    exit /b 1
)
echo [OK] Python found.

:: 2. Create venv
if not exist ".venv\" (
    echo [->] Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

:: 3. Upgrade pip
echo [->] Upgrading pip...
pip install --upgrade pip -q

:: 4. Install dependencies
echo [->] Installing dependencies (first run may take a few minutes)...
pip install -r requirements.txt -q

echo.
echo [OK] All dependencies installed.
echo [->] Launching SoundSplit...
echo.

python app.py
pause
