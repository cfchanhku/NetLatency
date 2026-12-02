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
if exist "build\pyinstaller" rmdir /s /q "build\pyinstaller"
if errorlevel 1 exit /b 1
if exist "dist" rmdir /s /q "dist"
if errorlevel 1 exit /b 1
mkdir "build\pyinstaller"
if errorlevel 1 exit /b 1
mkdir "dist"
if errorlevel 1 exit /b 1
set "VERSION_FILE=%CD%\build\version_info.txt"
set "RUNTIME_TMPDIR=%%LOCALAPPDATA%%/Temp"
"%PYTHON%" write_version_info.py "%VERSION_FILE%"
if errorlevel 1 exit /b 1

"%PYTHON%" -m PyInstaller --noconfirm --clean --onefile --windowed --noupx --collect-all tkinter --runtime-tmpdir "%RUNTIME_TMPDIR%" --version-file "%VERSION_FILE%" --workpath "build\pyinstaller\work" --specpath "build\pyinstaller" --distpath "dist" --name "NetLatency-%APP_VERSION%" app.py
if errorlevel 1 exit /b 1

set "ARTIFACT=dist\NetLatency-%APP_VERSION%.exe"
if not exist "%ARTIFACT%" (
    echo Expected executable %ARTIFACT% was not generated. 1>&2
    exit /b 1
)

set "ARCHIVE_CONTENTS=build\pyinstaller\archive_contents.txt"
"%PYTHON%" -m PyInstaller.utils.cliutils.archive_viewer --list --brief "%ARTIFACT%" > "%ARCHIVE_CONTENTS%"
if errorlevel 1 (
    echo Could not inspect the one-file executable contents. 1>&2
    exit /b 1
)
findstr /i /r "python[0-9][0-9]*\.dll" "%ARCHIVE_CONTENTS%" >nul
if errorlevel 1 (
    echo Python runtime DLL was not embedded in the executable. 1>&2
    exit /b 1
)
findstr /i /c:"VCRUNTIME140.dll" "%ARCHIVE_CONTENTS%" >nul
if errorlevel 1 (
    echo Microsoft Visual C++ runtime DLL was not embedded in the executable. 1>&2
    exit /b 1
)
findstr /i /c:"_tkinter.pyd" "%ARCHIVE_CONTENTS%" >nul
if errorlevel 1 (
    echo Tkinter native extension was not embedded in the executable. 1>&2
    exit /b 1
)
findstr /i /c:"_tcl_data\init.tcl" "%ARCHIVE_CONTENTS%" >nul
if errorlevel 1 (
    echo Tcl runtime resources were not embedded in the executable. 1>&2
    exit /b 1
)
findstr /i /c:"_tk_data\tk.tcl" "%ARCHIVE_CONTENTS%" >nul
if errorlevel 1 (
    echo Tk runtime resources were not embedded in the executable. 1>&2
    exit /b 1
)
findstr /i /c:"pyi-runtime-tmpdir %RUNTIME_TMPDIR%" "%ARCHIVE_CONTENTS%" >nul
if errorlevel 1 (
    echo User-local runtime extraction path was not embedded correctly. 1>&2
    echo Expected: %RUNTIME_TMPDIR% 1>&2
    exit /b 1
)

echo Build complete: %ARTIFACT%
echo Double-click this executable to run NetLatency.
endlocal
exit /b 0
