@echo off
rem Start the HRMS API for development, always with the project's own Python (venv).
rem Usage (Command Prompt, in the backend folder):   run-api
rem Stop it with Ctrl+C.

cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo The virtual environment is missing. Create it first:
    echo     python -m venv venv
    echo     venv\Scripts\python.exe -m pip install -r requirements-dev.txt
    exit /b 1
)

"venv\Scripts\python.exe" -m uvicorn app.main:app --reload
