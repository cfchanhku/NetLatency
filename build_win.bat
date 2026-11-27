@echo off
setlocal
cd /d "%~dp0"

REM Windows-only build; --onefile is intentional on Windows.
REM Install dependencies into the same Python environment used to build.
py -m pip install -r requirements.txt
if errorlevel 1 exit /b %errorlevel%

py -m PyInstaller --noconfirm --clean --onefile --windowed --name SmartPlayLatency app.py
if errorlevel 1 exit /b %errorlevel%

echo Build complete: dist\SmartPlayLatency.exe
endlocal
