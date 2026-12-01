#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

# Run on macOS with the same virtual environment that contains ntplib and PyInstaller activated.
# PyInstaller uses onedir; --onefile is intentionally omitted on macOS.
# Ad-hoc signing is the minimum macOS 26 AMFI accepts on arm64.
# A downloaded DMG still triggers the one-time Gatekeeper prompt; clear it with right-click -> Open.
PYTHON="${PYTHON:-python3}"
if ! VERSION="$("$PYTHON" -m version)"; then
    echo "Could not read the version from version.py." >&2
    exit 1
fi
if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "version.py did not return a semantic version." >&2
    exit 1
fi

APP="dist/NetLatency-$VERSION.app"
DMG="NetLatency-$VERSION.dmg"
VOLUME="NetLatency $VERSION"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1 &&
    git ls-files --error-unmatch -- "$DMG" >/dev/null 2>&1; then
    echo "Refusing to overwrite tracked release artifact: $DMG" >&2
    exit 1
fi

rm -rf build dist dmg_root

pyinstaller --noconfirm --onedir --windowed --collect-all tkinter --name "NetLatency-$VERSION" app.py

PLIST="$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $VERSION" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleVersion $VERSION" "$PLIST"

find "$APP" -type f -exec file {} \; | grep Mach-O | cut -d: -f1 | while IFS= read -r bin; do
    codesign --force --sign - --timestamp=none "$bin"
done

codesign --force --sign - --timestamp=none "$APP"
codesign --verify --verbose=2 "$APP" || {
    echo "codesign verify FAILED" >&2
    exit 1
}

mkdir -p dmg_root
cp -R "$APP" dmg_root/
ln -s /Applications dmg_root/Applications
printf 'First launch: right-click NetLatency-%s.app -> Open -> Open.\nIf macOS reports "damaged", run in Terminal:\n  xattr -cr /Applications/NetLatency-%s.app\n' \
    "$VERSION" "$VERSION" > dmg_root/README-FIRST.txt

hdiutil create -volname "$VOLUME" -srcfolder dmg_root -ov -format UDZO "$DMG"

dmg_size=$(du -h "$DMG" | awk '{print $1}')
printf 'App: %s\nDMG: %s\nDMG size: %s\nCodesign verify: PASS\n' \
    "$APP" "$DMG" "$dmg_size"
