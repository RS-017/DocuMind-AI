@echo off
title DocuMind AI Server
color 0A

echo.
echo  =============================================
echo     DocuMind AI - Intelligent PDF Chat
echo  =============================================
echo.

:: Check if virtual environment exists
if exist "venv\Scripts\activate.bat" (
    echo [*] Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo [!] Virtual environment not found.
    echo [*] Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo [*] Installing dependencies...
    pip install -r backend\requirements.txt
)

echo.
echo [*] Starting FastAPI server on http://localhost:8000
echo [*] Swagger API Docs at http://localhost:8000/api/docs
echo [*] Press Ctrl+C to stop the server.
echo.

uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

pause
