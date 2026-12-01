# Building the versioned Windows executable

Build on Windows with Python 3.9 or newer and Tkinter. `build_win.bat` selects
`py` when available and falls back to `python`, then uses that same command to
read the semantic version from `version.py`, install requirements, and build a
versioned, folder-style windowed app. It rejects an empty or invalid version.

## Version

From the project directory, print the current version with whichever Python
command is available:

```powershell
py -m version
```

If the `py` launcher is unavailable, use `python -m version`.
The version is never specified separately in the build command. Both the
executable and generated PyInstaller spec use the value read from the module.

## Build

```powershell
.\build_win.bat
```

The app executable is
`dist\NetLatency-<version>\NetLatency-<version>.exe`; distribute the entire
`dist\NetLatency-<version>\` folder so its bundled runtime files stay beside
the executable. The build grants the built-in Windows Users group read and
execute access to the complete bundle so standard accounts can run it. The
matching `NetLatency-<version>.spec` is ignored by Git through the `*.spec`
rule. The generated version resource file is stored under ignored `build/`.
The script uses the selected interpreter for the version query, metadata
generator, pip, and PyInstaller commands:

```batch
for /f "delims=" %%v in ('%PYTHON% -m version') do set "APP_VERSION=%%v"
"%PYTHON%" write_version_info.py "build\version_info.txt"
"%PYTHON%" -m PyInstaller --noconfirm --clean --onedir --windowed --version-file "build\version_info.txt" --name "NetLatency-%APP_VERSION%" app.py
```

`--onedir` keeps PyInstaller's runtime files in the versioned app folder
instead of extracting them to a temporary directory at startup; this avoids
the reported temp-directory creation failure. `--windowed` suppresses a
console window. `--clean` clears PyInstaller's analysis cache and
`--noconfirm` permits rebuilding without prompts. The build leaves unrelated
existing files in `dist` untouched.

## Versioned output

The version comes from `version.py` and changes every release. Distribute only
the complete versioned app folder; do not rename it or distribute just the
executable.

## Clean and rebuild

Remove the old versioned bundle and spec file, then rebuild:

```powershell
$python = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
$version = & $python -m version
$bundle = ".\dist\NetLatency-$version"
if (Test-Path $bundle) { Remove-Item $bundle -Recurse -Force }
Remove-Item ".\dist\NetLatency-$version.exe" -Force -ErrorAction SilentlyContinue
Remove-Item ".\NetLatency-$version.spec" -Force -ErrorAction SilentlyContinue
.\build_win.bat
```

## Verify and launch

```powershell
$python = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
$version = & $python -m version
$bundle = ".\dist\NetLatency-$version"
$artifact = Join-Path $bundle "NetLatency-$version.exe"
Get-Item $artifact | Select-Object Name, Length, LastWriteTime
Get-FileHash $artifact -Algorithm SHA256
Get-ChildItem $bundle
```

## Smoke test and distribution

Launch the versioned executable and confirm the window opens with its version
in the subtitle, stays within the usable screen, and shows all content without
scrolling when it fits. Check that the fixed status bar is readable, all
panels and the Help footer are reachable, and the chart remains at least
120 px high.

Repeat with English and Traditional Chinese at 100%, 125%, and 150% display
scaling. Toggle languages and confirm cached values do not change; then resize
the main window down to its allowed minimum and verify the vertical scrollbar
reveals every section without shrinking the chart or status bar. Confirm that
mouse-wheel scrolling over the main body does not take over Help or Report
text scrolling. The automated layout test iterates Tk scaling after creating
the widgets, so it does not replace checking a fresh launch at each native
display scale. At the minimum width, inspect the mode controls and metric
values for horizontal clipping as well.

The host starts empty; enter a host or the supported `1` shortcut and press
**Start**. Distribute the complete `dist\NetLatency-<version>\` folder, not
only its executable or stale bundles left from earlier builds. Zip the folder
intact if a single file is needed for transfer.

TCP 443 to the selected host, UDP 123 for the HKO clock, and ICMP/router
diagnostics depend on local network policy. Tests should use mocks and remain
offline.

Windows may display SmartScreen for the unsigned personal-use build. Public
distribution signing is outside this build process.

## Windows Details

The executable's Details tab shows FileVersion and ProductVersion derived
from `version.py`, along with the Network Latency Monitor product name and
description.

## Troubleshooting

If the expected versioned executable is missing, verify that `py -m version`
or `python -m version` prints the intended release version. Remove the
version-matched bundle and spec file, then rerun the build script. If the
application was copied without its companion files, copy the complete
versioned folder.
