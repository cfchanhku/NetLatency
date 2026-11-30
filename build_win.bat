@echo off
setlocal
cd /d "%~dp0"

REM Use a folder-style bundle to avoid runtime extraction through %TEMP%.
REM Install dependencies into the same Python environment used to build.
py -m pip install -r requirements.txt
if errorlevel 1 exit /b %errorlevel%

py -m PyInstaller --noconfirm --clean --onedir --contents-directory . --windowed --name NetLatency app.py
if errorlevel 1 exit /b %errorlevel%

if not exist "dist\NetLatency\" exit /b 1
robocopy "dist\NetLatency" "dist" /E /MOVE
if errorlevel 8 exit /b %errorlevel%
rmdir /s /q "dist\NetLatency"

echo Build complete: dist\NetLatency.exe (keep the full dist folder)
endlocal
