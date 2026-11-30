# Building the Windows desktop .exe

Step-by-step instructions for producing a standalone `NetLatency.exe` from this
Python/Tkinter app. Everything below runs on Windows only.

> **Verified build:** Windows, CPython 3.13.3 (Tk 8.6), PyInstaller 6.22.3,
> ntplib 0.4.0. Output: `dist\NetLatency.exe`, 11,239,455 bytes (about 10.7 MiB),
> SHA-256 `220E84BD3CA3D19D09383FE0D375BE307B21E2837A4FE2E2A0BD7510E2128496`,
> built on 2026-11-30 from the current sources in about 40 s.

## What the build produces

| Item | Value |
| --- | --- |
| Deliverable | `dist\NetLatency.exe` |
| Kind | Single file, windowed (no console), self-contained |
| Target PC needs | Nothing — no Python, no pip, no installer |
| Runtime files | None; the app reads no images, configs, or data files |
| Intermediates | `build\` and `NetLatency.spec` (safe to delete; git-ignored) |

The frozen executable bundles `app.py` with `advice.py`, `chart.py`, `i18n.py`,
`lan_diag.py`, `monitor.py`, `pulse.py`, `report.py`, `version.py`, the `ntplib`
runtime dependency, and the Tcl/Tk interpreter. PyInstaller cannot cross-compile, so a
Windows `.exe` must be built on Windows (the committed macOS `.dmg` is irrelevant here).

The name `NetLatency` matches the macOS build (`NetLatency.app`, `NetLatency.dmg`), so
all three release artifacts share one product name.

## 1. Install Python for Windows

1. Download CPython 3.9 or newer from <https://www.python.org/downloads/windows/>.
   64-bit Python produces a 64-bit `.exe`.
2. In the installer, keep **tcl/tk and IDLE** enabled (it is on by default). Tkinter is
   required; there is no pip package for it.
3. Keep **Add python.exe to PATH** enabled, or use the `py` launcher.

Verify in a new PowerShell window:

```powershell
py -3 --version
py -3 -c "import tkinter, sys; print(sys.executable, tkinter.TkVersion)"
```

The second command must print a Tk version such as `8.6`. If it raises
`ModuleNotFoundError`, modify the Python installation and add **tcl/tk and IDLE**.

Avoid the Microsoft Store "app execution alias" Python for building; PyInstaller and
`py` can resolve to the alias in `WindowsApps`. `py -3 -c "import sys; print(sys.executable)"`
should show a normal `...\Programs\Python\Python3xx\python.exe` path.

## 2. Get the project onto the Windows machine

```powershell
cd C:\Data\projects\NetLatency
```

The build reads only these tracked files: `app.py`, `advice.py`, `chart.py`, `i18n.py`,
`lan_diag.py`, `monitor.py`, `pulse.py`, `report.py`, `version.py` and
`requirements.txt`.

## 3. Install the build dependencies

`requirements.txt` contains `ntplib` (runtime), `pyinstaller` (the freezer), and
`pytest` (development tests only — it is not imported by the app and therefore not
bundled).

Using a project-local virtual environment is recommended, because it keeps the frozen
build reproducible and leaves the system Python untouched:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Notes:

- `.venv\` is git-ignored.
- If PowerShell blocks `Activate.ps1`, do not activate — call
  `.\.venv\Scripts\python.exe -m ...` directly, as shown above.
- Internet access is needed for this step only.

## 4. (Optional) Run the test suite first

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

`TEST_REPORT.md` records 220 passing tests for v1.20.2 on macOS. A Windows run here
gave 219 passed and 1 failed (`test_app_state.py::test_metrics_heading_retranslates_and_fits_default_window`),
which asserts on live widget widths; it needs a normally mapped desktop window and is
not a packaging problem. One test is marked `network` and is skipped when the monitored
host is unreachable; use `-m "not network"` to force all offline tests.

## 5. Build the executable

### Option A — the included script (one command)

```powershell
.\build_win.bat
```

`build_win.bat` changes to its own directory, runs
`py -m pip install -r requirements.txt`, then runs exactly:

```powershell
py -m PyInstaller --noconfirm --clean --onefile --windowed --name NetLatency app.py
```

and prints `Build complete: dist\NetLatency.exe`. It installs the dependencies into
whichever Python the `py` launcher selects (usually the system Python). If `py` is not
available, edit the script to use `python` instead of `py`.

### Option B — the same command in the virtual environment (verified path)

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name NetLatency app.py
```

### What the flags do

| Flag | Effect |
| --- | --- |
| `--onefile` | One `.exe` that unpacks to `%TEMP%\_MEIxxxxxx` at each launch; simpler to distribute, slightly slower to start |
| `--windowed` | No console window (`console=False` in the generated spec) |
| `--clean` | Discards the PyInstaller cache before analysing; run after changing dependencies |
| `--noconfirm` | Overwrites `build\` and `dist\` without prompting |
| `--name NetLatency` | Names the output `NetLatency.exe` and the spec file |

The app explicitly supports this mode: `lan_diag.py` runs `ping`, `tracert`, and
`route print` with `CREATE_NO_WINDOW` on Windows, so no black console windows flash
during Local Network probes.

## 6. Confirm the output

```powershell
Get-Item .\dist\NetLatency.exe | Select-Object Name, Length, LastWriteTime
Get-FileHash .\dist\NetLatency.exe -Algorithm SHA256
```

Expected size is roughly 10–12 MB. The hash changes on every build; record it if you
publish the file. `dist\` should contain exactly one executable; delete executables
from earlier experiments with other `--name` values.

## 7. Smoke-test the executable

1. Double-click `dist\NetLatency.exe` (or run `.\dist\NetLatency.exe`).
2. The window title is "Network Latency Monitor"; the Host field starts empty.
3. Type `1` and press `Enter` (it expands to `SmartPlay`), leave Interval at `2`.
4. Click **Start**.

Expected behaviour:

- The six pips beside the Metrics heading animate, Average and Gateway RTT flash.
- Latest/Average/Min/Max/Loss/Probes fill in, and the chart draws a green and a red
  curve over a scrolling 60-second axis.
- "HK Observatory Time" appears and ticks once per 100 ms (needs outbound UDP 123 to
  `stdtime.gov.hk`).
- The Local Network panel shows the default gateway (needs `route print`, `ping`) and
  the Gateway RTT updates every 10 seconds.
- "Record 1 min" auto-stops after 60 s and opens the Report window; **Copy** puts the
  text report on the clipboard. Manual mode never opens a report.
- Closing the window exits cleanly; nothing is written to disk or the registry.

The app needs these outbound paths at runtime: TCP 443 to the monitored host, UDP 123
for NTP, and ICMP/`tracert` for the Local Network panel. Corporate firewalls and
"block ping" policies degrade those panels but do not stop the latency measurement.

## 8. Distribute

Copy only `dist\NetLatency.exe` to the target PC. Because the build is unsigned:

- Windows SmartScreen may show "Windows protected your PC". Choose **More info** →
  **Run anyway**, or right-click the file → **Properties** → **Unblock**.
- Some antivirus engines flag PyInstaller one-file executables heuristically. If that
  happens, build with `--onedir` instead (ship the whole folder; faster startup, fewer
  false positives).
- Removing the warning for other users requires Authenticode code signing, which is out
  of scope for this personal build (see README "Unsigned builds").

## 9. Clean and rebuild

`build\`, `dist\`, `*.spec`, and `.venv\` are git-ignored. For a from-scratch build:

```powershell
Remove-Item -Recurse -Force .\build, .\dist, .\NetLatency.spec -ErrorAction SilentlyContinue
.\build_win.bat
```

## 10. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `'pyinstaller' is not recognized` | Use `python -m PyInstaller` (or `py -m PyInstaller`) so the interpreter running the build supplies PyInstaller |
| `No module named ntplib` at build or run time | Install `requirements.txt` into the same environment that runs PyInstaller |
| `ModuleNotFoundError: No module named 'tkinter'` | Reinstall CPython from python.org with **tcl/tk and IDLE**; the Store build cannot add it |
| Build fails with access/long-path errors | Build under a short path such as `C:\build\NetLatency`, and avoid OneDrive-synced folders |
| Antivirus deletes or quarantines the exe | Add an exclusion for the project folder, or use `--onedir` |
| App starts then closes immediately, nothing visible | Rebuild with `--console` instead of `--windowed` (`--name NetLatencyDebug`) and run it from PowerShell to see the traceback |
| NTP time stays "unavailable" | UDP 123 is blocked; the latency metrics still work |
| Black console windows flash every 10 s | An old build predating the `CREATE_NO_WINDOW` fix in `lan_diag.py`; rebuild |
| Report/labels clipped, or DPI blur | Right-click the exe → Properties → Compatibility → override high DPI scaling; the UI is fixed at a 480×640 minimum |

## 11. Optional extras

**Console build for diagnostics** (shows the `[ntp] ...` stderr messages the windowed
build hides):

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --console --name NetLatencyDebug app.py
```

**Custom icon** (the repository ships only a macOS `icon-windowed.icns`; Windows needs
an `.ico`):

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed --icon app.ico --name NetLatency app.py
```

`--icon` changes the file/Explorer icon only. The Tk title-bar icon needs a runtime call
plus a bundled image, e.g. `root.iconphoto(True, tk.PhotoImage(file=...))` together with
`--add-data`.

**Version metadata** (shows "1.20.3" on the file's Details tab). Create
`version_info.txt` with the `VSVersionInfo(...)` PyInstaller format, keep
`filevers`/`prodvers` in sync with `version.py`, then add
`--version-file version_info.txt`. The repo does not currently ship this file.

## 12. Where the name appears

`NetLatency` is now the single name used by `build_win.bat`, `build_mac.sh`, `README.md`
(macOS command), and `architecture.md` (Packaging Strategy). If the name changes again,
update all four in the same commit, delete stale `dist\*.exe` and `*.spec` files, and
rebuild, because PyInstaller derives both names from `--name` at build time.
