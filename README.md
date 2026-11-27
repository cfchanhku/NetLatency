# Network Latency Monitor

A personal desktop network latency monitor for a public booking website. It measures TCP connection latency and displays Hong Kong Observatory time via NTP. It does not automate bookings or improve booking success rates.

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
pyinstaller --onefile --windowed --name NetworkLatencyMonitor app.py
```

### macOS

```bash
pyinstaller --windowed --name NetworkLatencyMonitor app.py
```

PyInstaller cannot cross-compile; build separately on each target operating system.

## Unsigned builds

- Windows may display a Microsoft Defender SmartScreen warning for the unsigned executable.
- On macOS, Control-click or right-click the app and choose **Open** to launch the unsigned build.
- Public distribution would require code signing and notarization; these are out of scope for this personal release.

## Limitations

TCP handshake latency is not queue speed and does not predict booking outcomes. NTP time precision depends on network conditions and is at the millisecond level, not an atomic-clock guarantee.
