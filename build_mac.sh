#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

# Run on macOS with the same virtual environment that contains ntplib and PyInstaller activated.
# PyInstaller defaults to onedir; --onefile is intentionally omitted on macOS.
# Ad-hoc signing is the minimum macOS 26 AMFI accepts on arm64.
# A downloaded DMG still triggers the one-time Gatekeeper prompt; clear it with right-click -> Open.
rm -rf build dist dmg_root NetLatency.dmg

pyinstaller --noconfirm --windowed --collect-all tkinter --name NetLatency app.py

find dist/NetLatency.app -type f -exec file {} \; | grep Mach-O | cut -d: -f1 | while IFS= read -r bin; do
    codesign --force --sign - --timestamp=none "$bin"
done

codesign --force --sign - --timestamp=none dist/NetLatency.app
codesign --verify --verbose=2 dist/NetLatency.app || {
    echo "codesign verify FAILED" >&2
    exit 1
}

mkdir -p dmg_root
cp -R dist/NetLatency.app dmg_root/
ln -s /Applications dmg_root/Applications
printf 'First launch: right-click NetLatency.app -> Open -> Open.\nIf macOS reports "damaged", run in Terminal:\n  xattr -cr /Applications/NetLatency.app\n' > dmg_root/README-FIRST.txt

hdiutil create -volname "NetLatency" -srcfolder dmg_root -ov -format UDZO NetLatency.dmg

dmg_size=$(du -h NetLatency.dmg | awk '{print $1}')
printf 'App: %s\nDMG: %s\nDMG size: %s\nCodesign verify: PASS\n' \
    "dist/NetLatency.app" "NetLatency.dmg" "$dmg_size"
