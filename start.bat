@echo off
setlocal
cd /d "%~dp0"

echo ==========================================================
echo  SLAM-AR Indoor Navigation Assistant - Start
echo ==========================================================

if not exist .venv (
    echo ERROR: Virtual environment not found.
    echo        Please run setup.bat first.
    pause
    exit /b 1
)

echo [1/2] Starting FastAPI backend on http://127.0.0.1:8000 ...
start "SLAM-AR Backend (FastAPI)" cmd /k "call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

echo [2/2] Starting Vite frontend on http://127.0.0.1:5173 ...
start "SLAM-AR Frontend (Vite)" cmd /k "cd frontend && call npm run dev"

echo.
echo ==========================================================
echo  Frontend : http://127.0.0.1:5173
echo  API docs : http://127.0.0.1:8000/docs
echo  (Allow a few seconds for both servers to boot.)
echo ==========================================================
pause
