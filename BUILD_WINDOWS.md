# Building the Windows single-file executable

Build on Windows with Python 3.9 or newer and Tkinter available. PyInstaller
does not cross-compile, so `build_win.bat` must be run on Windows. The script
selects `py` when available and otherwise `python`, validates the version in
`version.py`, installs `requirements.txt`, and builds with that interpreter.

## Build and distribute

From the project directory, run:

```powershell
.\build_win.bat
```

The build produces exactly one runnable artifact:

```text
dist\NetLatency-<version>.exe
```

Distribute the `.exe` directly. Users double-click it to run the app; Python,
dependencies, an installer, and a ZIP archive are not required. PyInstaller's
one-file executable embeds the bootloader, Python DLL/runtime, Tkinter native
extension and Tcl/Tk resources, native libraries, and application resources.

Each build removes the old `dist` output and isolated PyInstaller work/spec
directories. Before succeeding, the script inspects the executable archive
and checks for the Python DLL, Visual C++ runtime DLL, Tkinter extension,
Tcl/Tk resources, and the per-user runtime extraction path.

To print the current version:

```powershell
py -m version
```

If `py` is unavailable, use `python -m version`.

The executable is unsigned and Windows may display Microsoft Defender
SmartScreen. Users should only choose the Windows-provided run option if they
trust the source. Public release signing is not configured.

## Runtime extraction and cleanup

PyInstaller one-file startup extracts its embedded files to
`%LOCALAPPDATA%\Temp\_MEI<random>`. The executable embeds
`%LOCALAPPDATA%` as an environment variable, so each user gets a separate
directory; it does not rely on the current working directory, source tree, or
build virtual environment. This runtime path intentionally overrides
`%TEMP%` and `%TMP%`, so invalid temp variables do not prevent extraction.
The user must have a writable `%LOCALAPPDATA%\Temp` directory; no administrator
rights are needed. PyInstaller restricts each `_MEI...` directory to the
current user and removes it when the app exits normally. A crash or forced
termination can leave an `_MEI...` directory behind. After closing all
NetLatency processes, users can remove stale `_MEI...` directories from the
path above.

If startup still reports a temporary-directory error, check that
`%LOCALAPPDATA%\Temp` exists, has free space, and allows the current user to
create and execute files. Antivirus, Controlled Folder Access, or organization
policy may block extraction; allow the downloaded executable and the per-user
runtime directory only if the release is trusted. Do not work around this by
extracting to a shared, globally writable folder.

For macOS, run `./build_mac.sh` on macOS and distribute
`NetLatency-<version>.dmg`; see the build overview in
[README.md](README.md). PyInstaller does not cross-compile between platforms.

## Smoke test and distribution

Launch the generated executable from a clean location outside the source tree
and confirm the window opens with its version
in the subtitle, stays within the usable screen, and shows all content without
scrolling when it fits. Check that the fixed status bar is readable, all
panels and the Help footer are reachable, and the chart remains at least
120 px high.

Repeat with English and Traditional Chinese at 100%, 125%, and 150% display
scaling. Toggle languages and confirm cached values do not change; then resize
the main window down to its allowed minimum and verify the vertical scrollbar
reveals every section without shrinking the chart or status bar. Confirm that
mouse-wheel scrolling over the main body does not take over Help or Report
text scrolling. In the Request Path panel, apply enough probes to verify that
the per-probe history has its own working scrollbar, counts failed probes, and
keeps earlier displayed values when DNS refreshes. The automated layout test
iterates Tk scaling after creating the widgets, so it does not replace checking
a fresh launch at each native display scale. At the minimum width, inspect the mode controls and metric
values for horizontal clipping as well.

The host starts empty; enter a host or the supported `1` shortcut and press
**Start**. For a stronger portability check, launch the executable on a clean
Windows machine without Python installed; do not copy any adjacent build files.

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

If the expected executable is missing, verify that `py -m version` or
`python -m version` prints the intended release version, then rerun the build
script. If startup reports that the Python DLL cannot load, confirm the build
completed the embedded-runtime checks and that `%LOCALAPPDATA%\Temp` exists,
is writable and executable, and has free space. The build is configured to
avoid `%TEMP%`/`%TMP%`; check antivirus or
organization policy if the app still cannot extract. Rebuild on Windows with
the script; do not copy a Python DLL beside the executable.
