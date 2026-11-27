@echo off
REM Windows-only build; --onefile is intentional on Windows.
pyinstaller --onefile --windowed --name SmartPlayLatency app.py
