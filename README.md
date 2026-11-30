# Network Latency Monitor

A personal desktop network latency monitor for a public booking website. It measures site TCP latency, reports DNS and router-to-site path diagnostics, and displays Hong Kong Observatory time via NTP. It does not automate bookings or improve booking success rates.

The Request Path panel and timed reports include:

- **Click -> Router:** time from Start to the first router-probe reply.
- **DNS Resolve + IP:** hostname-resolution time, resolved IP, and address family.
- **Router -> Site (WAN):** site RTT minus router RTT for matched probes.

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

## Build

Run the matching build script from the project directory, or use its command directly.

### Windows

```powershell
.\build_win.bat
```

The script produces `dist\NetLatency.exe`.

### macOS

```bash
pyinstaller --windowed --name NetLatency app.py
```

PyInstaller cannot cross-compile; build separately on each target operating system.

## Unsigned builds

- Windows may display a Microsoft Defender SmartScreen warning for the unsigned executable.
- On macOS, Control-click or right-click the app and choose **Open** to launch the unsigned build.
- Public distribution would require code signing and notarization; these are out of scope for this personal release.

## Limitations

TCP handshake latency is not queue speed and does not predict booking outcomes. NTP time precision depends on network conditions and is at the millisecond level, not an atomic-clock guarantee.
