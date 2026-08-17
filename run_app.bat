@echo off
echo Starting Document Data Extractor Web App...
cd /d "%~dp0"
set PYTHONPATH=%~dp0;%~dp0src
py app.py
pause
