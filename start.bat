@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (py -3 panel\server.py & goto :eof)
where python >nul 2>nul && (python panel\server.py & goto :eof)
echo Python 3 was not found.
echo Install it from https://www.python.org/downloads/ (tick "Add python.exe to PATH"), then double-click start.bat again.
pause
