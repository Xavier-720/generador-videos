@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Generando el video de la presentacion...
python generar_video.py
echo.
pause
