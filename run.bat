@echo off
title Smart Bridge Health Monitoring System
color 0B
echo ====================================================================
echo   SMART BRIDGE HEALTH MONITORING SYSTEM - COLLEGE PHYSICS PBL
echo ====================================================================
echo.
echo [*] Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Python not found in system PATH.
    echo [*] Attempting to locate Python launcher...
    py --version >nul 2>&1
    if %errorlevel% equ 0 (
        set PYCMD=py
    ) else (
        set PYCMD=C:\Users\Dell\AppData\Local\Programs\Python\Python312\python.exe
    )
) else (
    set PYCMD=python
)

echo [*] Using: %PYCMD%
echo [*] Installing / verifying dependencies from requirements.txt...
%PYCMD% -m pip install -r requirements.txt --quiet

echo.
echo ====================================================================
echo [*] Launching Smart Bridge Web Server...
echo [*] Open your web browser and navigate to:
echo.
echo       http://localhost:5000
echo.
echo [*] Press Ctrl+C in this terminal window to stop the server.
echo ====================================================================
echo.

%PYCMD% app.py
pause
