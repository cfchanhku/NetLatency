from pathlib import Path
import re
import sys

import version


def write_version_info(output_path):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version.__version__)
    if match is None:
        raise ValueError("version.py must contain a semantic version")

    version_tuple = tuple(int(part) for part in match.groups()) + (0,)
    version_tuple_text = ", ".join(str(part) for part in version_tuple)
    version_string = version.__version__ + ".0"
    original_filename = f"NetLatency-{version.__version__}.exe"
    internal_name = f"NetLatency-{version.__version__}"
    content = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({version_tuple_text}),
    prodvers=({version_tuple_text}),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
    ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        '040904B0',
        [
        StringStruct('CompanyName', 'Tin 7 Development Team'),
        StringStruct('FileDescription', 'Network Latency Monitor'),
        StringStruct('FileVersion', '{version_string}'),
        StringStruct('InternalName', '{internal_name}'),
        StringStruct('OriginalFilename', '{original_filename}'),
        StringStruct('ProductName', 'Network Latency Monitor'),
        StringStruct('ProductVersion', '{version_string}')
        ])
      ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: write_version_info.py OUTPUT_PATH")
    write_version_info(sys.argv[1])


if __name__ == "__main__":
    main()
