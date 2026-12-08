@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo Install Python 3.11 and enable Add Python to PATH.
    pause
    exit /b 1
)
python -c "import PySide6, pygame, numpy, mido" >nul 2>nul
if errorlevel 1 (
    echo Python dependencies are missing. Run:
    echo python -m pip install -r requirements.txt
    pause
    exit /b 1
)
python main.py
if errorlevel 1 pause
