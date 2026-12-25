@echo off
if /i "%~1"=="setup" (python -X utf8 "%~dp0scripts\setup.py" & exit /b)
if not exist "%~dp0tools\venv\Scripts\python.exe" (echo Run this first: .\lab setup & exit /b 1)
"%~dp0tools\venv\Scripts\python.exe" -X utf8 "%~dp0scripts\lab.py" %*
