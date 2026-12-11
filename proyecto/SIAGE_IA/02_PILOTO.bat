@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe scripts\pilot.py --method qlora --examples 8
exit /b %errorlevel%
