from pathlib import Path
import re

import version


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_version_is_strict_semantic_version():
    assert re.fullmatch(r"\d+\.\d+\.\d+", version.__version__)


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
