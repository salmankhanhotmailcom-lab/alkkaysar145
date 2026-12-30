@echo off
cd /d "%~dp0"
"C:\Users\salma\AppData\Local\Python\bin\python.exe" -m pip install --quiet Pillow
"C:\Users\salma\AppData\Local\Python\bin\python.exe" "fetch_covers.py"
"C:\Users\salma\AppData\Local\Python\bin\python.exe" "launcher.py"
if errorlevel 1 pause
