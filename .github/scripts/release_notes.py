"""Print the release notes for one version from CHANGELOG.md.

Usage: python3 release_notes.py X.Y.Z   (exit code 1 if the section is missing or empty)
"""

import re
import sys
from pathlib import Path

RESTART = "Nach dem Update Home Assistant neu starten."


def section(changelog: str, version: str) -> str:
    """Body of '## [version]' up to the next version heading, headings shifted to '##'."""
    match = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|^\[[^\]]+\]: |\Z)", changelog, re.M | re.S)
    if not match:
        return ""
    return re.sub(r"^### ", "## ", match.group(1), flags=re.M).strip()


def main() -> int:
    version = sys.argv[1]
    body = section(Path("CHANGELOG.md").read_text(encoding="utf-8"), version)
    if not body:
        print(f"CHANGELOG.md has no section for {version}", file=sys.stderr)
        return 1
    print(f"{body}\n\n{RESTART}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
