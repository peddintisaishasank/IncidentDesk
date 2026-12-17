@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv || goto failed
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
if not exist .env copy .env.example .env
set OPEN_BROWSER=yes
.venv\Scripts\python.exe launch.py
:failed
pause
