"""The release check of the roadmap: nothing planned is forgotten."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location(
    "check_roadmap", ROOT / ".github" / "scripts" / "check_roadmap.py"
)
check_roadmap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_roadmap)

EN = "## Version 2.0 – being tested\n## Version 2.1 – planned\n[Details](x/issues/1)\n"
DE = "## Version 2.0 – im Test\n## Version 2.1 – geplant\n[Details](x/issues/1)\n"


@pytest.mark.parametrize(
    ("version", "found"),
    [("1.6.5", 0), ("2.0.0b9", 0), ("2.0.0", 2), ("2.0.3", 2), ("2.1.0", 4), ("2.10.0", 4)],
)
def test_version_still_on_the_roadmap(version: str, found: int) -> None:
    assert len(check_roadmap.problems(version, {"en": EN, "de": DE})) == found


def test_languages_differ() -> None:
    assert check_roadmap.problems("1.6.5", {"en": EN, "de": DE.replace("issues/1", "issues/2")})
    assert check_roadmap.problems("1.6.5", {"en": EN, "de": DE.replace("2.1", "2.2")})


def test_roadmap_of_the_repository() -> None:
    pages = {name: (ROOT / name).read_text(encoding="utf-8") for name in check_roadmap.PAGES}
    # There may be no planned version, but every heading of one has to be recognized.
    for page in pages.values():
        assert len(check_roadmap.versions(page)) == page.count("\n## Version")
    assert not check_roadmap.problems("0.0.1", pages)
