@echo off
cd /d "%~dp0"
if "%~1"=="" (echo Indique carpeta de fuentes & exit /b 2)
if "%~2"=="" (
  py -3.11 scripts\audit_sources.py "%~1"
) else (
  py -3.11 scripts\audit_sources.py "%~1" --manifest "%~2"
)
exit /b %errorlevel%
