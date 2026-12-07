# Network Latency Monitor

A personal desktop network latency monitor for a public booking website. It measures site TCP latency, reports DNS and router-to-site path diagnostics, and displays Hong Kong Observatory time via NTP. It does not automate bookings or improve booking success rates.

Below the header and Part I recording-mode row, the main window places the
Host/Interval controls, five metric values and six-pip indicator, Reset/Start,
**Atomic Clock (HK Observatory)**, Part II Scheduled Click, Request Path,
Local Network, the assessment, the chart, and Help/status. The metrics are
inside Part I above Reset/Start; there is no separate Metrics section. The
running Average is drawn on the chart and included in reports, but is not one
of the five displayed metric values.

The clock caption and time value are bold; red is visual emphasis only, not a
time-sync health indicator. The Request Path and Local Network section
titles are bold at 10 pt. The Request Path history list is black with green
text, and a line of space precedes Local Network.

The visible Request Path panel includes:

- **Click -> Router:** time from Start to the first router-probe reply.
- **DNS Resolve + IP:** hostname-resolution time, resolved IP, and address family.
- **Router -> Site (WAN):** site RTT minus router RTT for matched probes.
- **Click -> Server (1-way):** DNS lookup duration plus half the latest site
  RTT, shown with its DNS and path components as an estimate.

A scrollable per-probe list and a compact dark average-latency KPI card stay
in the left column. The right column shows the Atomic Clock with the same
bold 10 pt prefix and red full timestamp (`YYYY-MM-DD HH:MM:SS.mmm`) as
Part I, followed by the current UTC time minus the one-way average. The two
columns stack on narrower windows. Schedule start clears any prior
UTC-minus-average readout; it remains clear while Part I is idle to avoid
showing stale values.

Read this as the estimated time from Start until the first request packet
reaches the server, not the time for the server to finish responding.
The one-way estimate stays pending until DNS and a site RTT are available. DNS
failure makes it unavailable because the hostname fallback would include DNS
inside the RTT. Stop retains the last value; Reset clears it.

Read the WAN difference as an estimate, not an exact measurement: router and site probes can use different protocols or router ports, and a non-positive difference is shown as probe noise. DNS times near zero are normal when the operating system answers from cache. These values describe network-path timing; they do not predict booking or queue outcomes.

## Part II - Scheduled Click

The Part I - Network Latency Test row contains the recording mode options on
the right. The Part II - Scheduled Click panel can move the pointer and click
once at a future time using the Hong Kong Observatory clock. Schedule start
automatically synchronizes HKO time when needed; Part I does not need to be
started.

1. Enter a future time as `HH:MM:SS.mmm` (for example, `07:00:00.250`). The
   time is interpreted on the current HKO date in UTC+8; past times and
   invalid values are rejected.
2. Click **Select Area** to open the picker; the button changes to **Cancel**
   while it is open. Click and drag across the target area. Drag the
   rectangle's center to reposition it or use its corner and edge handles to
   resize it. The borderless picker covers the virtual desktop for
   multi-monitor selection (Windows virtual-screen metrics and macOS
   CoreGraphics bounds) and shows a semi-transparent yellow circle with a
   cursor crosshair. Returned coordinates are global screen coordinates.
3. Press **Enter** or double-click to confirm. The selected coordinates
   appear in the panel and the button returns to **Select Area**. Click
   **Cancel** or press **Escape** to clear the current selection so you can
   reselect an area.
4. Press **Schedule start** to synchronize HKO time if necessary and schedule
   one left click at the center of the selected rectangle. The button changes
   to **Stop** while Part II is active; press it to cancel a pending sync or
   armed click. When Part I is idle, this also stops the HKO tick and freezes
   its last displayed time. If Part I is running, its clock continues
   undisturbed. Use **Test Click** for an immediate click at the same center.

The clicker does not submit bookings or interact with booking workflows.

## Requirements

- Python 3.9 or newer with Tkinter available.
- `pynput` is required for Scheduled Click pointer control and is installed
  with the project requirements.
- Install Python packages:

  ```bash
  pip install -r requirements.txt
  ```

On Homebrew Python, install the matching `python-tk` formula if importing Tkinter fails because `_tkinter` is missing.

## Run from source

```bash
python app.py
```

At startup, the main window sizes itself from the current language's measured
content and the usable screen area. On small or high-DPI displays, scroll the
main body vertically to reach its panels when the usable screen cannot fit
the content. On a normal desktop, the body scrollbar stays hidden when the
auto-fitted window can show every panel. The status bar occupies a separate
fixed row and stays visible while the body scrolls.

## Build

The build scripts read and validate the semantic version from `version.py` at
build time. PyInstaller does not cross-compile; build each artifact on its
target operating system using Python 3.9 or newer with Tkinter available.
Neither build requires Python on users' machines.

### Windows

```powershell
.\build_win.bat
```

This builds one directly runnable file:
`dist\NetLatency-<version>.exe`. Distribute that `.exe`; users double-click it
to run the app. It embeds the Python runtime, Python DLL, Tkinter/Tcl/Tk
resources, native libraries, and application dependencies. Users do not need
Python, dependencies, or an installer. A ZIP is optional for transporting the
EXE, not required to run it. At startup, the one-file bootloader extracts to a
per-run `_MEI...` folder under `%LOCALAPPDATA%\Temp`, rather than using
`%TEMP%` or `%TMP%`.

### macOS

```bash
./build_mac.sh
```

This builds `dist/NetLatency-<version>.app` and
`NetLatency-<version>.dmg`. Distribute the `.dmg`; users double-click it to
mount the image, then open or drag the `.app`. The app bundle contains its
Python runtime, Tkinter/Tcl/Tk resources, native libraries, and application
dependencies. Users do not need Python, dependencies, an installer, or a ZIP
archive. PyInstaller does not cross-compile; build each artifact on its target
operating system.

## Unsigned builds

- Windows may show Microsoft Defender SmartScreen for the unsigned executable.
- macOS bundles are ad-hoc signed but not Developer ID signed or notarized.
  Gatekeeper may warn or block a downloaded app; Control-click/right-click it
  and choose **Open**, or allow it under **Privacy & Security** after the
  first-launch block.
- Public distribution should use Developer ID signing and notarization; they
  are not configured by these build scripts.

See [BUILD_WINDOWS.md](BUILD_WINDOWS.md) for Windows build details.

## Limitations

TCP handshake latency is not queue speed and does not predict booking outcomes. NTP time precision depends on network conditions and is at the millisecond level, not an atomic-clock guarantee.
