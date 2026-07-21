@echo off
cd /d "%~dp0"
set PYTHON_CMD=python
where py >nul 2>nul
if not errorlevel 1 set PYTHON_CMD=py
%PYTHON_CMD% start.py
