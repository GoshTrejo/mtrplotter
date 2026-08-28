@echo off
title PingPlotter Hybrid - Running as Administrator
echo.
echo  ========================================
echo   PingPlotter Hybrid Monitor
echo   Alienware Edition
echo  ========================================
echo.
echo  Checking administrator privileges...
echo.

net session >nul 2>&1
if %errorLevel% == 0 (
    echo  [OK] Running as Administrator
    echo.
    python "%~dp0pingplot.py"
) else (
    echo  [!] Not running as Administrator
    echo.
    echo  Requesting elevation...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

pause
