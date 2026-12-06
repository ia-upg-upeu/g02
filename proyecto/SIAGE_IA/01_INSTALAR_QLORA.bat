@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements-qlora.txt || exit /b 1
.venv\Scripts\python.exe -m pip check || exit /b 1
if not exist outputs mkdir outputs
.venv\Scripts\python.exe -m pip freeze > outputs\dependencias_qlora.txt
