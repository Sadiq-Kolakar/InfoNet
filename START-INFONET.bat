
@echo off
title INFONET Launcher
cd /d "%~dp0"

echo ====================================
echo        INFONET DEVELOPMENT
echo ====================================

if not exist "backend\.venv\Scripts\python.exe" (
    echo ERROR: Backend virtual environment not found.
    pause
    exit /b 1
)

if not exist "frontend\package.json" (
    echo ERROR: Frontend package.json not found.
    pause
    exit /b 1
)

echo Starting FastAPI backend...
start "INFONET Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn infonet_api.app:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo Starting Vite frontend...
start "INFONET Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo ====================================
echo Backend:  http://127.0.0.1:8000
echo API Docs: http://127.0.0.1:8000/docs
echo Frontend: http://localhost:5173
echo ====================================
echo.
pause
