@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
"C:\Users\salma\AppData\Local\Python\bin\python.exe" -m pip install -r requirements.txt
"C:\Users\salma\AppData\Local\Python\bin\python.exe" bot.py
if errorlevel 1 pause
