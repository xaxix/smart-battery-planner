"""HACS installs the zip attached to each release; its name must match everywhere."""

import json
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_hacs_installs_the_release_zip() -> None:
    """hacs.json names the zip that the release workflow builds and attaches."""
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    assert hacs["zip_release"] is True
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert f"zip -q -r -X ../../{hacs['filename']} ." in workflow
    assert f'gh release create "$TAG" {hacs["filename"]} ' in workflow
