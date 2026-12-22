@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Environnement Python absent. Consultez la section Demarrage du README.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m app.launch %*
if errorlevel 1 (
    echo Verifiez les prerequis dans le README avant de relancer l'application.
    pause
    exit /b 1
)
