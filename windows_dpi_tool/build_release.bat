@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Run setup.bat first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m pip install -r build-requirements.txt
if errorlevel 1 goto failed

if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --uac-admin --name WindowsDpiHelper app.py
if errorlevel 1 goto failed

if not exist "public" mkdir "public"
if not exist "dist\WindowsDpiHelper\licenses" mkdir "dist\WindowsDpiHelper\licenses"
copy /y "THIRD-PARTY-NOTICES.txt" "dist\WindowsDpiHelper\licenses\THIRD-PARTY-NOTICES.txt" >nul
if errorlevel 1 goto failed
copy /y ".venv\Lib\site-packages\pydivert-4.0.1.dist-info\licenses\LICENSE*" "dist\WindowsDpiHelper\licenses\" >nul
if errorlevel 1 goto failed
copy /y ".venv\Lib\site-packages\PyInstaller-6.22.3.dist-info\licenses\COPYING.txt" "dist\WindowsDpiHelper\licenses\PyInstaller-COPYING.txt" >nul
if errorlevel 1 goto failed

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path '%~dp0dist\WindowsDpiHelper' -DestinationPath '%~dp0public\windows-dpi-helper-windows-x64.zip' -Force"
if errorlevel 1 goto failed

echo Package created: public\windows-dpi-helper-windows-x64.zip
pause
exit /b 0

:failed
echo Package build failed.
pause
exit /b 1
