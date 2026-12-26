@echo off
cd /d "%~dp0"
python "%~dp0starta_lek.py"
if errorlevel 1 (
    echo.
    echo Kunde inte starta servern. Kontrollera att Python ar installerat.
    pause
)
