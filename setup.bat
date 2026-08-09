@echo off
setlocal
cd /d "%~dp0"

echo ==========================================================
echo  SLAM-AR Indoor Navigation Assistant - Setup
echo ==========================================================
echo.

echo [1/3] Creating Python virtual environment (.venv) ...
if not exist .venv (
    python -m venv .venv
    if errorlevel 1 (
        echo ERROR: Failed to create venv. Is Python 3.9+ installed and on PATH?
        pause
        exit /b 1
    )
) else (
    echo  - .venv already exists, skipping.
)

echo.
echo [2/3] Installing Python dependencies ...
call .venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: pip install failed.
    pause
    exit /b 1
)

echo.
echo [3/3] Installing frontend dependencies (npm) ...
where npm >nul 2>nul
if errorlevel 1 (
    echo WARNING: npm not found. Install Node.js 18+ then run: cd frontend ^&^& npm install
) else (
    cd frontend
    call npm install
    cd ..
)

echo.
echo ==========================================================
echo  Setup complete!
echo.
echo  Run start.bat to launch the demo, then open:
echo    Frontend : http://127.0.0.1:5173
echo    API docs : http://127.0.0.1:8000/docs
echo ==========================================================
pause
