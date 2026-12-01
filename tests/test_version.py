from pathlib import Path
import re
import subprocess
import sys

import version


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_version_is_strict_semantic_version():
    assert re.fullmatch(r"\d+\.\d+\.\d+", version.__version__)


def test_version_module_prints_only_the_current_version():
    result = subprocess.run(
        [sys.executable, "-m", "version"],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    assert result.stdout == f"{version.__version__}\n"
    assert result.stderr == ""


def test_version_info_writer_uses_version_and_product_metadata(tmp_path):
    output_path = tmp_path / "build" / "version_info.txt"
    subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "write_version_info.py"),
            str(output_path),
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    content = output_path.read_text(encoding="utf-8")
    version_tuple = ", ".join(version.__version__.split(".") + ["0"])
    version_string = version.__version__ + ".0"

    assert f"filevers=({version_tuple})" in content
    assert f"prodvers=({version_tuple})" in content
    assert "StringStruct('CompanyName', 'Tin 7 Development Team')" in content
    assert "StringStruct('ProductName', 'Network Latency Monitor')" in content
    assert "StringStruct('FileDescription', 'Network Latency Monitor')" in content
    assert f"StringStruct('FileVersion', '{version_string}')" in content
    assert f"StringStruct('ProductVersion', '{version_string}')" in content
    assert (
        f"StringStruct('OriginalFilename', "
        f"'NetLatency-{version.__version__}.exe')"
    ) in content


def test_build_scripts_use_dynamic_versioned_names_and_required_modes():
    windows = (PROJECT_ROOT / "build_win.bat").read_text(encoding="utf-8")
    macos = (PROJECT_ROOT / "build_mac.sh").read_text(encoding="utf-8")
    gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")

    assert "where py" in windows
    assert 'set "PYTHON=py"' in windows
    assert "where python" in windows
    assert 'set "PYTHON=python"' in windows
    assert "for /f \"delims=\" %%v in ('%PYTHON% -m version')" in windows
    assert '"%PYTHON%" -m pip install -r requirements.txt' in windows
    assert '"%PYTHON%" -m PyInstaller' in windows
    assert '"%PYTHON%" write_version_info.py "build\\version_info.txt"' in windows
    assert '--version-file "build\\version_info.txt"' in windows
    assert "findstr /r /x" in windows
    assert 'set APP_VERSION| findstr /r /x "APP_VERSION=' in windows
    assert "--onedir --windowed" in windows
    assert "--onefile" not in windows
    assert (
        'dist\\NetLatency-%APP_VERSION%\\NetLatency-%APP_VERSION%.exe'
        in windows
    )
    assert (
        'icacls "dist\\NetLatency-%APP_VERSION%" /grant '
        '"*S-1-5-32-545:(OI)(CI)RX" /T /C'
    ) in windows
    assert 'NetLatency-%APP_VERSION%' in windows
    assert 'NetLatency-%APP_VERSION%.spec' in windows
    assert "*.spec" in gitignore
    assert "build/" in gitignore
    assert 'PYTHON="${PYTHON:-python3}"' in macos
    assert 'VERSION="$("$PYTHON" -m version)"' in macos
    assert "--onedir --windowed --collect-all tkinter" in macos
    assert 'APP="dist/NetLatency-$VERSION.app"' in macos
    assert 'DMG="NetLatency-$VERSION.dmg"' in macos
    assert 'VOLUME="NetLatency $VERSION"' in macos
    assert 'rm -rf build dist dmg_root' in macos
    assert "codesign --verify" in macos
    assert 'Set :CFBundleShortVersionString $VERSION' in macos
    assert 'Set :CFBundleVersion $VERSION' in macos
    assert macos.index("pyinstaller ") < macos.index("PlistBuddy")
    assert macos.index("PlistBuddy") < macos.index("codesign --force")
    assert 'hdiutil create' in macos
    assert 'cp -R "$APP" dmg_root/' in macos


def test_build_scripts_and_docs_do_not_use_legacy_fixed_artifact_names():
    files = (
        list(PROJECT_ROOT.glob("*.md"))
        + list(PROJECT_ROOT.glob("*.bat"))
        + list(PROJECT_ROOT.glob("*.sh"))
    )
    fixed_names = ("NetLatency.exe", "NetLatency.app", "NetLatency.dmg")

    for path in files:
        content = path.read_text(encoding="utf-8")
        assert not any(name in content for name in fixed_names), path.name


def test_architecture_version_matches():
    architecture = (PROJECT_ROOT / "architecture.md").read_text(
        encoding="utf-8"
    )
    version_line = next(
        (line for line in architecture.splitlines() if line.startswith("Version:")),
        None,
    )
    assert version_line is not None, (
        "architecture.md must contain a line starting with 'Version:'."
    )
    architecture_version = version_line.partition(":")[2].strip()
    assert architecture_version == version.__version__, (
        "architecture.md Version header does not match version.py; "
        "update architecture.md to match version.__version__."
    )


def test_changelog_contains_version_heading():
    changelog = (PROJECT_ROOT / "changelog.md").read_text(encoding="utf-8")
    assert f"## [{version.__version__}]" in changelog, (
        "Add a changelog.md heading for version.__version__."
    )
