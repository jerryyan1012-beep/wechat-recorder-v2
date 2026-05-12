@echo off
chcp 65001 >nul
title WeChat Call Recorder

echo ========================================
echo    WeChat Call Recorder
echo ========================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found!
    echo Please install Python 3.10+ from https://python.org
    echo Make sure to check "Add Python to PATH"
    pause
    exit /b 1
)

echo [INFO] Python found
echo [INFO] Installing dependencies...
pip install -q sounddevice soundfile numpy PyQt6

echo [INFO] Starting application...
python main_gui.py

if errorlevel 1 (
    echo.
    echo [ERROR] Application crashed
    pause
)
