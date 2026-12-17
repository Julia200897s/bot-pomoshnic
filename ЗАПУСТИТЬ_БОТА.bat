@echo off
chcp 65001 >nul
cd /d "%~dp0"
where ollama >nul 2>nul
if errorlevel 1 (
    echo Ollama not found.
    pause
    exit /b 1
)
py web_app.py
pause