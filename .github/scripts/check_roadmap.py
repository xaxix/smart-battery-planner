"""Stop a release while the roadmap still lists its version as to come.

Usage: python3 check_roadmap.py X.Y.Z   (exit code 1 with the reasons)

Finished points leave the roadmap (they are in the CHANGELOG), others move to a later
version. Pre-releases (X.Y.ZbN) may still be listed. Both languages list the same
versions and issues.
"""

from pathlib import Path
import re
import sys

PAGES = ("docs/en/roadmap.md", "docs/de/roadmap.md")


def versions(page: str) -> list[tuple[int, int]]:
    """Versions with a section of their own."""
    found = re.findall(r"^## Version (\d+)\.(\d+)\b", page, re.M)
    return [(int(major), int(minor)) for major, minor in found]


def issues(page: str) -> list[str]:
    """Numbers of the linked issues."""
    return re.findall(r"/issues/(\d+)", page)


def problems(version: str, pages: dict[str, str]) -> list[str]:
    """Reasons not to release ``version``."""
    result = []
    first, *others = pages.values()
    if any(versions(page) != versions(first) or issues(page) != issues(first) for page in others):
        result.append("The languages of the roadmap list different versions or issues")
    if final := re.fullmatch(r"(\d+)\.(\d+)\.\d+", version):
        released = (int(final[1]), int(final[2]))
        result += [
            f"{name} still lists version {major}.{minor} as to come"
            for name, page in pages.items()
            for major, minor in versions(page)
            if (major, minor) <= released
        ]
    return result


def main() -> int:
    """Check the pages of the repository."""
    pages = {name: Path(name).read_text(encoding="utf-8") for name in PAGES}
    found = problems(sys.argv[1], pages)
    for problem in found:
        print(f"::error::{problem}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
