# Building the versioned Windows executable

Build on Windows with Python 3.9 or newer and Tkinter. `build_win.bat` selects
`py` when available and falls back to `python`, then uses that same command to
read the semantic version from `version.py`, install requirements, and build
the single-file, windowed executable. It rejects an empty or invalid version.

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

The deliverables are `dist\NetLatency-<version>.exe` and
`NetLatency-<version>.spec` (ignored by Git through the `*.spec` rule). The
generated version resource file is stored under ignored `build/`. The script
uses the selected interpreter for the version query, metadata generator, pip,
and PyInstaller commands:

```batch
for /f "delims=" %%v in ('%PYTHON% -m version') do set "APP_VERSION=%%v"
"%PYTHON%" write_version_info.py "build\version_info.txt"
"%PYTHON%" -m PyInstaller --noconfirm --clean --onefile --windowed --version-file "build\version_info.txt" --name "NetLatency-%APP_VERSION%" app.py
```

`--onefile` creates a self-contained executable; `--windowed` suppresses a
console window. `--clean` clears PyInstaller's analysis cache and
`--noconfirm` permits rebuilding without prompts. The build leaves unrelated
existing files in `dist` untouched.

## Versioned output

The version comes from `version.py` and changes every release. Remove stale
`dist\*.exe` files before distributing a new build; distribute only the
versioned executable.

## Clean and rebuild

Remove the old executables and versioned spec files, then rebuild:

```powershell
Remove-Item .\dist\*.exe -Force -ErrorAction SilentlyContinue
Remove-Item .\NetLatency-*.spec -Force -ErrorAction SilentlyContinue
.\build_win.bat
```

## Verify and launch

```powershell
$python = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
$version = & $python -m version
$artifact = ".\dist\NetLatency-$version.exe"
Get-Item $artifact | Select-Object Name, Length, LastWriteTime
Get-FileHash $artifact -Algorithm SHA256
```

## Smoke test and distribution

Launch the versioned executable and confirm the window opens with its version
in the subtitle. The host starts empty; enter a host or the supported `1`
shortcut and press **Start**. Distribute `dist\NetLatency-<version>.exe`, not
stale executables left from earlier builds.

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
or `python -m version` prints the intended release version. Remove stale
`dist\*.exe` files and `NetLatency-*.spec` files, then rerun the build script.
