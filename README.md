# Network Latency Monitor

A personal desktop network latency monitor for a public booking website. It measures site TCP latency, reports DNS and router-to-site path diagnostics, and displays Hong Kong Observatory time via NTP. It does not automate bookings or improve booking success rates.

The visible Request Path panel includes:

- **Click -> Router:** time from Start to the first router-probe reply.
- **DNS Resolve + IP:** hostname-resolution time, resolved IP, and address family.
- **Router -> Site (WAN):** site RTT minus router RTT for matched probes.
- **Click -> Server (1-way):** DNS lookup duration plus half the latest site
  RTT, shown with its DNS and path components as an estimate.

Read this as the estimated time from Start until the first request packet
reaches the server, not the time for the server to finish responding.
The one-way estimate stays pending until DNS and a site RTT are available. DNS
failure makes it unavailable because the hostname fallback would include DNS
inside the RTT. Stop retains the last value; Reset clears it.

Read the WAN difference as an estimate, not an exact measurement: router and site probes can use different protocols or router ports, and a non-positive difference is shown as probe noise. DNS times near zero are normal when the operating system answers from cache. These values describe network-path timing; they do not predict booking or queue outcomes.

## Requirements

- Python 3.9 or newer with Tkinter available.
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
main body vertically to reach its panels; the status bar occupies a separate
fixed row and stays visible while the body scrolls.

## Build

The build scripts read and validate the semantic version from `version.py` at
build time. The `<version>` placeholder comes from that file and changes with
every release. Run the matching script on the target operating system:

### Windows

```powershell
.\build_win.bat
```

This produces a windowed app in
`dist\NetLatency-<version>\NetLatency-<version>.exe`. Distribute the complete
`dist\NetLatency-<version>\` folder (or an archive containing that folder),
not only the executable. The folder-style build avoids PyInstaller one-file
startup extraction to a temporary directory.

### macOS

```bash
./build_mac.sh
```

This produces `dist/NetLatency-<version>.app` and
`NetLatency-<version>.dmg`. The app bundle is ad-hoc signed and verified.
Finder's Get Info for the app bundle shows the version from `version.py`.
`py -m version` prints the current version. PyInstaller cannot cross-compile;
build separately on each target operating system.

## Unsigned builds

- Windows may display a Microsoft Defender SmartScreen warning for the unsigned executable.
- On macOS, Control-click or right-click the app and choose **Open** to launch the unsigned build.
- Public distribution would require code signing and notarization; these are out of scope for this personal release.

## Limitations

TCP handshake latency is not queue speed and does not predict booking outcomes. NTP time precision depends on network conditions and is at the millisecond level, not an atomic-clock guarantee.
