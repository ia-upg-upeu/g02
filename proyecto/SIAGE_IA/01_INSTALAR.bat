@echo off
cd /d "%~dp0"
py -3.11 -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu || exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements-llm.txt || exit /b 1
.venv\Scripts\python.exe -m pip check || exit /b 1
if not exist outputs mkdir outputs
.venv\Scripts\python.exe -m pip freeze > outputs\dependencias_base.txt
