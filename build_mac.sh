#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

# Run on macOS with Python 3.9+ and Tkinter available.
# PyInstaller uses onedir; --onefile is intentionally omitted on macOS.
# The bundle is ad-hoc signed, not Developer ID signed or notarized.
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
STAGING="build/dmg_root"
MOUNT_POINT="build/dmg_mount"
MOUNTED=0

cleanup() {
    if [[ "$MOUNTED" == 1 ]]; then
        hdiutil detach "$MOUNT_POINT" >/dev/null
    fi
}
trap cleanup EXIT

if git rev-parse --is-inside-work-tree >/dev/null 2>&1 &&
    git ls-files --error-unmatch -- "$DMG" >/dev/null 2>&1; then
    echo "Refusing to overwrite tracked release artifact: $DMG" >&2
    exit 1
fi

rm -rf build dist
mkdir -p "$STAGING"

"$PYTHON" -m pip install -r requirements.txt
"$PYTHON" -m PyInstaller --noconfirm --clean --onedir --windowed --collect-all tkinter --workpath "build/pyinstaller/work" --specpath "build/pyinstaller" --distpath "dist" --name "NetLatency-$VERSION" app.py

PLIST="$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $VERSION" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleVersion $VERSION" "$PLIST"

if [[ ! -x "$APP/Contents/MacOS/NetLatency-$VERSION" ]]; then
    echo "Expected executable was not generated inside $APP." >&2
    exit 1
fi
if [[ ! -d "$APP/Contents/Frameworks/Python.framework" &&
    ! -d "$APP/Contents/Resources/Python.framework" ]]; then
    echo "Python.framework was not included in the app bundle." >&2
    exit 1
fi
if ! find "$APP/Contents" -type f -name '_tkinter*.so' -print -quit | grep -q .; then
    echo "Tkinter native extension was not included in the app bundle." >&2
    exit 1
fi
if ! find "$APP/Contents" -type f -name 'libtcl*.dylib' -print -quit | grep -q . ||
    ! find "$APP/Contents" -type f -name 'init.tcl' -print -quit | grep -q . ||
    ! find "$APP/Contents" -type f -name 'tk.tcl' -print -quit | grep -q .; then
    echo "Tcl/Tk runtime libraries or resources were not included in the app bundle." >&2
    exit 1
fi

find "$APP" -type f -exec file {} \; | grep Mach-O | cut -d: -f1 | while IFS= read -r bin; do
    codesign --force --sign - --timestamp=none "$bin"
done

codesign --force --deep --sign - --timestamp=none "$APP"
codesign --verify --deep --strict --verbose=2 "$APP" || {
    echo "codesign verify FAILED" >&2
    exit 1
}

cp -R "$APP" "$STAGING/"
ln -s /Applications "$STAGING/Applications"
printf 'If Gatekeeper blocks this unsigned, unnotarized app, Control-click NetLatency-%s.app and choose Open, or allow it in System Settings > Privacy & Security.\n' \
    "$VERSION" > "$STAGING/README-FIRST.txt"

hdiutil create -volname "$VOLUME" -srcfolder "$STAGING" -ov -format UDZO "$DMG"
if [[ ! -s "$DMG" ]]; then
    echo "Expected portable DMG was not created." >&2
    exit 1
fi
mkdir -p "$MOUNT_POINT"
hdiutil attach -nobrowse -readonly -mountpoint "$MOUNT_POINT" "$DMG"
MOUNTED=1
if [[ ! -x "$MOUNT_POINT/NetLatency-$VERSION.app/Contents/MacOS/NetLatency-$VERSION" ]]; then
    echo "The portable DMG does not contain the expected runnable app." >&2
    exit 1
fi
codesign --verify --deep --strict --verbose=2 "$MOUNT_POINT/NetLatency-$VERSION.app"
hdiutil detach "$MOUNT_POINT" >/dev/null
MOUNTED=0

dmg_size=$(du -h "$DMG" | awk '{print $1}')
printf 'App: %s\nDMG: %s\nDMG size: %s\nCodesign verify: PASS\nDMG contents: PASS\n' \
    "$APP" "$DMG" "$dmg_size"
