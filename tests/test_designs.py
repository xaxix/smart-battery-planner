"""Designs of the energy flow card from files: only descriptions, no code, no links."""

from collections.abc import Callable
import json
from pathlib import Path
import re
from typing import Any

import pytest

from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.designs import (
    DESIGNS_DIR,
    DesignError,
    create_own_folder,
    parse_design,
    read_design,
    read_designs,
    remove_own_folder,
)
from homeassistant.core import HomeAssistant

from .test_panel import _setup

EXAMPLES = DESIGNS_DIR.parents[3] / "docs" / "design-examples"
FILES = [*sorted(DESIGNS_DIR.iterdir()), *sorted(EXAMPLES.iterdir())]
TEMPLATE = json.loads((DESIGNS_DIR / "tablet.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_design_files_are_allowed(path: Path) -> None:
    """Every contributed design passes the check that Home Assistant uses as well."""
    assert path.suffix == ".json", "only .json files belong in this folder"
    try:
        read_design(path)
    except DesignError as err:
        pytest.fail(f"{path.name}: {err}")


@pytest.mark.parametrize("language", ["de", "en"])
def test_example_of_the_instructions(language: str) -> None:
    """People copy the example, so it has to work."""
    page = DESIGNS_DIR.parents[3] / "docs" / language / "designs.md"
    examples = re.findall(r"```json\n(.*?)```", page.read_text(encoding="utf-8"), re.DOTALL)
    assert len(examples) == 1
    parse_design(examples[0])


def _change(change: Callable[[dict[str, Any]], Any]) -> str:
    design = json.loads(json.dumps(TEMPLATE))
    change(design)
    return json.dumps(design)


def _add(**element: Any) -> Callable[[dict[str, Any]], Any]:
    return lambda d: d["elements"].append(element)


TEXT = {"type": "text", "x": 10, "y": 10}
MISTAKES = {
    "script": (
        _add(type="script", text="alert(1)"),
        "type: has to be one of|has to be one of: value",
    ),
    "html": (_add(**TEXT, text="<b>x</b>"), "element 17, text: must not contain"),
    "link": (_add(**TEXT, text="https://example.com"), "must not contain links"),
    "image": (_add(type="image", href="https://example.com/a.png"), "has to be one of"),
    "handler": (
        _add(**TEXT, text="x", onclick="alert(1)"),
        "element 17, onclick: is not known here",
    ),
    "color": (_add(**TEXT, text="x", color="red;} body{"), "element 17, color: has to be a color"),
    "color url": (lambda d: d.update(background="url(//a.b/c)"), "background: has to be a color"),
    "color name": (lambda d: d.update(colors={"url": "#000000"}), "colors, url: is not known here"),
    "number as text": (_add(type="icon", icon="pv", x="10", y=1), "without quotation marks"),
    "true is no number": (_add(type="icon", icon="pv", x=True, y=1), "without quotation marks"),
    "outside": (_add(type="icon", icon="pv", x=900, y=1), "element 17: lies outside the picture"),
    "circle outside": (_add(type="circle", x=5, y=50, radius=10), "lies outside"),
    "point": (_add(type="line", points=[[1, 2], [3]]), "a point has two numbers"),
    "curve": (
        _add(type="line", points=[[1, 2], [3, 4]], curved=True),
        "a curved line needs 3 points",
    ),
    "unknown value": (_add(type="value", value="constructor", x=1, y=1), "has to be one of"),
    "no english name": (lambda d: d.update(name={"de": "Kacheln"}), "name, en: is missing"),
    "missing value": (lambda d: d["elements"].pop(7), "the value pv.power is missing"),
    "too many": (lambda d: d["elements"].extend(d["elements"] * 10), "needs 1 to 150 elements"),
    "details": (lambda d: d.update(details="yes"), "details: has to be true or false"),
    "element": (lambda d: d["elements"].append("x"), "curly brackets"),
}


@pytest.mark.parametrize(("change", "reason"), MISTAKES.values(), ids=list(MISTAKES))
def test_mistakes_are_rejected_with_a_reason(change: Any, reason: str) -> None:
    with pytest.raises(DesignError, match=reason):
        parse_design(_change(change))


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ('{\n"name": "x"\n"width": 1}', "line 3"),
        ('{"name": "a", "name": "b"}', "used twice"),
        (_change(_add(type="icon", icon="pv", x=float("nan"), y=1)), "has to be a number from"),
        ("[" * 100_000, "cannot be read"),
        ("[]", "expected a dictionary"),
    ],
)
def test_unreadable_files(text: str, reason: str) -> None:
    with pytest.raises(DesignError, match=reason):
        parse_design(text)


def test_all_shapes_are_allowed() -> None:
    shapes = [
        {"type": "rect", "x": 1, "y": 1, "width": 50, "height": 20, "radius": 4, "border": "pv"},
        {"type": "circle", "x": 50, "y": 50, "radius": 10, "color": "#112233", "show": "battery"},
        {"type": "line", "points": [[1, 1], [5, 5]], "width": 1},
        {"type": "text", "x": 5, "y": 9, "text": {"en": "Sun", "de": "Sonne"}, "align": "left"},
    ]
    design = parse_design(_change(lambda d: d["elements"].extend(shapes)))
    assert design["elements"][-4:] == shapes


def test_file_names_and_folder(tmp_path: Path) -> None:
    good = json.dumps(TEMPLATE)
    for name in ("my-tiles.json", "standard.json", "My Tiles.json"):
        (tmp_path / name).write_text(good, encoding="utf-8")
    (tmp_path / "large.json").write_text(good + " " * 30_000, encoding="utf-8")
    (tmp_path / "binary.json").write_bytes(b"\xff\xfe\x00")
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    result = read_designs(tmp_path)
    assert list(result["designs"]) == ["my-tiles"]
    assert set(result["errors"]) == {"standard", "My Tiles", "large", "binary"}


def test_own_design_replaces_the_one_of_the_integration(tmp_path: Path) -> None:
    """The same file name: the own design counts, and its mistake is shown."""
    assert set(read_designs(DESIGNS_DIR, tmp_path / "missing")["designs"]) >= {"tablet", "list"}
    own = tmp_path / "tablet.json"
    own.write_text(_change(lambda d: d.update(width=999)), encoding="utf-8")
    result = read_designs(DESIGNS_DIR, tmp_path)
    assert result["designs"]["tablet"]["width"] == 999
    assert result["errors"] == {}
    own.write_text("{", encoding="utf-8")
    result = read_designs(DESIGNS_DIR, tmp_path)
    assert "tablet" not in result["designs"]
    assert list(result["errors"]) == ["tablet"]


async def test_folder_for_own_designs(hass: HomeAssistant, hass_ws_client, tmp_path: Path) -> None:
    """Created at the start, outside the folder that updates replace; only removed if empty."""
    hass.config.config_dir = str(tmp_path)
    entry = await _setup(hass)
    folder = tmp_path / "smart_battery_planner" / "designs"
    assert folder.is_dir()
    (folder / "my-tiles.json").write_text(json.dumps(TEMPLATE), encoding="utf-8")
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/designs"})
    answer = await client.receive_json()
    assert {"my-tiles", "tablet", "list"} <= set(answer["result"]["designs"])
    await hass.config_entries.async_remove(entry.entry_id)
    assert (folder / "my-tiles.json").is_file()
    (folder / "my-tiles.json").unlink()
    remove_own_folder(folder)
    assert not folder.parent.exists()


def test_folder_that_cannot_be_created(tmp_path: Path) -> None:
    """Nothing else may fail because of it."""
    (tmp_path / "file").write_text("x", encoding="utf-8")
    create_own_folder(tmp_path / "file" / "designs")
    remove_own_folder(tmp_path / "file" / "designs")


async def test_every_user_gets_the_designs(
    hass: HomeAssistant, hass_ws_client, hass_read_only_access_token: str
) -> None:
    """A tablet on the wall often uses an account without administrator rights."""
    await _setup(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": f"{DOMAIN}/designs"})
    answer = await client.receive_json()
    assert answer["success"]
    assert answer["result"]["designs"]["tablet"]["details"] is False
    assert answer["result"]["errors"] == {}
