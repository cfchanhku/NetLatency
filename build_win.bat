@echo off
setlocal
cd /d "%~dp0"

set "PYTHON="
where py >nul 2>nul
if not errorlevel 1 set "PYTHON=py"
if not defined PYTHON (
    where python >nul 2>nul
    if not errorlevel 1 set "PYTHON=python"
)
if not defined PYTHON (
    echo Could not find the Python launcher py or python on PATH. 1>&2
    exit /b 1
)

set "APP_VERSION="
for /f "delims=" %%v in ('%PYTHON% -m version') do set "APP_VERSION=%%v"
if not defined APP_VERSION (
    echo Could not read the version from version.py. 1>&2
    exit /b 1
)
set APP_VERSION| findstr /r /x "APP_VERSION=[0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*" >nul
if errorlevel 1 (
    echo version.py did not return a valid semantic version. 1>&2
    exit /b 1
)

REM Install dependencies into the same Python environment used to build.
"%PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

if not exist "build" mkdir "build"
if errorlevel 1 exit /b 1
"%PYTHON%" write_version_info.py "build\version_info.txt"
if errorlevel 1 exit /b 1

"%PYTHON%" -m PyInstaller --noconfirm --clean --onedir --windowed --version-file "build\version_info.txt" --name "NetLatency-%APP_VERSION%" app.py
if errorlevel 1 exit /b 1

if not exist "NetLatency-%APP_VERSION%.spec" (
    echo Expected spec file NetLatency-%APP_VERSION%.spec was not generated. 1>&2
    exit /b 1
)
if not exist "dist\NetLatency-%APP_VERSION%\NetLatency-%APP_VERSION%.exe" (
    echo Expected executable dist\NetLatency-%APP_VERSION%\NetLatency-%APP_VERSION%.exe was not generated. 1>&2
    exit /b 1
)

icacls "dist\NetLatency-%APP_VERSION%" /grant "*S-1-5-32-545:(OI)(CI)RX" /T /C >nul
if errorlevel 1 (
    echo Could not grant standard users read and execute access to the app folder. 1>&2
    exit /b 1
)

echo Build complete: dist\NetLatency-%APP_VERSION%\
echo Standard users have read and execute access to the bundle.
echo Distribute the complete versioned folder, not only the executable.
endlocal
exit /b 0
