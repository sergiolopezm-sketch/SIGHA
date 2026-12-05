@echo off
chcp 65001 > nul
title SIGHA - Sistema de Gestion de Horarios ULS

echo ============================================================
echo   Iniciando SIGHA (Universidad de La Serena)
echo ============================================================
echo.

cd /d "%~dp0\sigha"

:: 1. Iniciar Backend FastAPI si no esta corriendo en el puerto 8000
netstat -ano | findstr :8000 > nul
if %errorlevel% neq 0 (
    echo [1/3] Iniciando servidor Backend FastAPI en puerto 8000...
    start "SIGHA Backend (FastAPI)" /min cmd /c "cd /d %~dp0\sigha\backend && set PYTHONPATH=. && .venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
) else (
    echo [1/3] Backend ya se encuentra activo en http://localhost:8000
)

:: 2. Iniciar Frontend Vite si no esta corriendo en el puerto 5173
netstat -ano | findstr :5173 > nul
if %errorlevel% neq 0 (
    echo [2/3] Iniciando servidor Frontend Vite en puerto 5173...
    start "SIGHA Frontend (Vite)" /min cmd /c "cd /d %~dp0\sigha\frontend && npm run dev -- --host 0.0.0.0 --port 5173"
) else (
    echo [2/3] Frontend ya se encuentra activo en http://localhost:5173
)

:: 3. Esperar 2 segundos y abrir en el navegador
echo [3/3] Abriendo navegador en http://localhost:5173 ...
timeout /t 2 /nobreak > nul
start http://localhost:5173/

echo.
echo ============================================================
echo   SIGHA esta en ejecucion:
echo   - Frontend: http://localhost:5173
echo   - Backend:  http://localhost:8000/docs
echo ============================================================
echo.
timeout /t 5 > nul
exit
