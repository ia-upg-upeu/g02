@echo off
cd /d "%~dp0"
py -0p
where git
py -3.11 scripts\diagnose.py
exit /b %errorlevel%
