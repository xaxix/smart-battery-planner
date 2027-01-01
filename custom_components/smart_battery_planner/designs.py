"""Designs of the "energy flow" card that are described in a file.

A design is a JSON file: in ``frontend/designs`` those that come with the integration, in
``smart_battery_planner/designs`` of the configuration folder those of the user, which no
update touches. It only says which shape or value goes
where; it contains no program code and loads nothing from elsewhere. Everything that is
not expressly allowed here is rejected. The card only gets designs that passed, and the
tests check the files that come with the integration in the same way.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from contextlib import suppress
import json
import math
from pathlib import Path
import re
from typing import Any, Final

import voluptuous as vol

DESIGNS_DIR: Final = Path(__file__).parent / "frontend" / "designs"
OWN_DIR: Final = ("smart_battery_planner", "designs")  # in the configuration folder
BUILT_IN: Final = frozenset({"standard", "dark", "simple", "house"})
MAX_BYTES: Final = 20_000
FILE_NAME: Final = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
HEX_COLOR: Final = re.compile(r"#[0-9a-fA-F]{6}")
COLORS: Final = ("text", "card", "pv", "grid", "battery", "device")
FLOWS: Final = ("pvHouse", "pvBattery", "pvGrid", "gridHouse", "batteryHouse", "gridBattery")
VALUES: Final = (
    "pv.power",
    "pv.name",
    "grid.power",
    "grid.name",
    "grid.state",
    "battery.power",
    "battery.soc",
    "battery.name",
    "battery.state",
    "battery.short",
    "house.power",
    "house.name",
    *(f"flow.{flow}" for flow in FLOWS),
)
# Every design shows the same: one value of each group has to be there.
NEEDED: Final = (
    ("pv.power",),
    ("grid.power",),
    ("grid.state",),
    ("battery.soc", "battery.power"),
    ("battery.state", "battery.short"),
    ("house.power",),
)


class DesignError(Exception):
    """A design file that is not allowed, with the reason."""


def _number(low: float, high: float) -> Callable[[Any], float]:
    def check(value: Any) -> float:
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise vol.Invalid("has to be a number without quotation marks")
        if not math.isfinite(value) or not low <= value <= high:
            raise vol.Invalid(f"has to be a number from {low:g} to {high:g}")
        return value

    return check


def _one_of(allowed: Iterable[str]) -> Callable[[Any], str]:
    names = tuple(allowed)

    def check(value: Any) -> str:
        if not isinstance(value, str) or value not in names:
            raise vol.Invalid(f"has to be one of: {', '.join(names)}")
        return value

    return check


def _color(value: Any) -> str:
    if isinstance(value, str) and (value in COLORS or HEX_COLOR.fullmatch(value)):
        return value
    raise vol.Invalid(f"has to be a color like #1a2b3c or one of: {', '.join(COLORS)}")


def _hex_color(value: Any) -> str:
    if isinstance(value, str) and HEX_COLOR.fullmatch(value):
        return value
    raise vol.Invalid("has to be a color like #1a2b3c")


def _background(value: Any) -> str:
    """Return a color or one of the pictures that come with the integration."""
    if value in ("house", "flat"):
        return str(value)
    try:
        return _hex_color(value)
    except vol.Invalid as err:
        raise vol.Invalid('has to be a color like #1a2b3c, "house" or "flat"') from err


def _words(value: Any) -> str:
    if not isinstance(value, str) or not 0 < len(value.strip()) <= 40:
        raise vol.Invalid("has to be a text of 1 to 40 characters")
    if re.search(r"[<>]|://|www\.", value, re.IGNORECASE):
        raise vol.Invalid("must not contain links or the characters < and >")
    return value


def _translated(value: Any) -> Any:
    """Return a text for everyone, or one per language with at least English."""
    if not isinstance(value, dict):
        return _words(value)
    language = vol.Match(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$", msg="is not a language")
    return vol.Schema({vol.Required("en"): _words, language: _words})(value)


def _flag(value: Any) -> bool:
    if not isinstance(value, bool):
        raise vol.Invalid("has to be true or false")
    return value


def _point(value: Any) -> list[float]:
    if not isinstance(value, list) or len(value) != 2:
        raise vol.Invalid("a point has two numbers, for example [180, 97]")
    return [_number(0, 1000)(part) for part in value]


POSITION: Final = _number(0, 1000)
LENGTH: Final = _number(0.5, 1000)
LOOK: Final = {
    vol.Optional("color"): _color,
    vol.Optional("opacity"): _number(0, 1),
    vol.Optional("show"): _one_of(("pv", "battery")),
}
SHAPE: Final = LOOK | {
    vol.Optional("border"): _color,
    vol.Optional("border_width"): _number(0.5, 20),
}
PLACE: Final = {vol.Required("x"): POSITION, vol.Required("y"): POSITION}
LETTERS: Final = {
    vol.Optional("size"): _number(8, 120),
    vol.Optional("weight"): _one_of(("normal", "bold")),
    vol.Optional("align"): _one_of(("left", "center", "right")),
}
ELEMENTS: Final = {
    "value": vol.Schema(PLACE | LETTERS | LOOK | {vol.Required("value"): _one_of(VALUES)}),
    "text": vol.Schema(PLACE | LETTERS | LOOK | {vol.Required("text"): _translated}),
    "icon": vol.Schema(
        PLACE
        | LOOK
        | {
            vol.Required("icon"): _one_of(("pv", "grid", "battery", "house")),
            vol.Optional("scale"): _number(0.5, 10),
        }
    ),
    "rect": vol.Schema(
        PLACE
        | SHAPE
        | {
            vol.Required("width"): LENGTH,
            vol.Required("height"): LENGTH,
            vol.Optional("radius"): _number(0, 500),
        }
    ),
    "circle": vol.Schema(PLACE | SHAPE | {vol.Required("radius"): LENGTH}),
    "line": vol.Schema(
        LOOK
        | {
            vol.Required("points"): vol.All(
                [_point], vol.Length(min=2, max=20, msg="needs 2 to 20 points")
            ),
            vol.Optional("flow"): _one_of(FLOWS),
            vol.Optional("width"): _number(0.5, 20),
            vol.Optional("curved"): _flag,
        }
    ),
    "ring": vol.Schema(
        PLACE
        | {
            vol.Required("radius"): LENGTH,
            vol.Optional("width"): _number(0.5, 20),
            vol.Optional("show"): _one_of(("pv", "battery")),
        }
    ),
}


def _element(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise vol.Invalid("has to be written in curly brackets { }")
    kind = _one_of(ELEMENTS)(value.get("type"))
    rest = {key: part for key, part in value.items() if key != "type"}
    return {"type": kind, **ELEMENTS[kind](rest)}


PALETTE: Final = vol.Schema(
    dict.fromkeys((vol.Optional(name) for name in COLORS if name != "card"), _hex_color)
)
DESIGN: Final = vol.Schema(
    {
        vol.Required("name"): _translated,
        vol.Optional("author"): _words,
        vol.Required("width"): _number(200, 1000),
        vol.Required("height"): _number(100, 1000),
        vol.Optional("background"): _background,
        vol.Optional("colors"): PALETTE,
        vol.Optional("details", default=True): _flag,
        vol.Required("devices"): {
            vol.Required("x"): POSITION,
            vol.Required("y"): POSITION,
            vol.Required("width"): _number(160, 1000),
            vol.Optional("gap"): _number(0, 50),
            vol.Optional("radius"): _number(0, 29),
        },
        vol.Required("elements"): vol.All(
            [_element], vol.Length(min=1, max=150, msg="needs 1 to 150 elements")
        ),
    }
)


def _corners(element: dict[str, Any]) -> list[list[float]]:
    """Points that have to lie inside the picture."""
    if element["type"] == "line":
        points: list[list[float]] = element["points"]
        if not element.get("curved") or len(points) != 3:
            return points
        # The middle point pulls the line towards itself, the line does not reach it.
        start, pull, end = points
        return [start, [(a + 2 * b + c) / 4 for a, b, c in zip(start, pull, end, strict=True)], end]
    x, y = element["x"], element["y"]
    if element["type"] == "rect":
        return [[x, y], [x + element["width"], y + element["height"]]]
    if element["type"] in ("circle", "ring"):
        r = element["radius"]
        return [[x - r, y - r], [x + r, y + r]]
    return [[x, y]]


def _check_whole(design: dict[str, Any]) -> None:
    """Check what concerns more than one line: size and complete values."""
    width, height = design["width"], design["height"]
    for index, element in enumerate(design["elements"]):
        if element.get("curved") and len(element["points"]) != 3:
            raise DesignError(f"element {index + 1}: a curved line needs 3 points")
        if any(not (0 <= x <= width and 0 <= y <= height) for x, y in _corners(element)):
            raise DesignError(
                f"element {index + 1}: lies outside the picture ({width:g} x {height:g})"
            )
    if design["devices"]["x"] + design["devices"]["width"] > width:
        raise DesignError("devices: lies outside the picture")
    shown = {element.get("value") for element in design["elements"] if "show" not in element}
    for group in NEEDED:
        if shown.isdisjoint(group):
            raise DesignError(f"the value {' or '.join(group)} is missing")


def _reason(err: vol.Invalid) -> str:
    """Describe a mistake with its place: "element 3, x: has to be a number"."""
    first = err.errors[0] if isinstance(err, vol.MultipleInvalid) else err
    path = [str(part + 1) if isinstance(part, int) else str(part) for part in first.path]
    place = ", ".join(path).replace("elements, ", "element ")
    message = {
        "extra keys not allowed": "is not known here",
        "required key not provided": "is missing",
    }.get(first.msg, first.msg)
    return f"{place}: {message}" if place else str(message)


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise DesignError("a name is used twice in the same curly brackets")
    return result


def parse_design(text: str) -> dict[str, Any]:
    """Return the checked design, or raise DesignError with the reason."""
    try:
        data = json.loads(text, object_pairs_hook=_no_duplicates)
        design: dict[str, Any] = DESIGN(data)
    except json.JSONDecodeError as err:
        raise DesignError(f"line {err.lineno}: {err.msg}") from err
    except (RecursionError, ValueError) as err:
        raise DesignError("cannot be read") from err
    except vol.Invalid as err:
        raise DesignError(_reason(err)) from err
    _check_whole(design)
    return design


def read_design(path: Path) -> dict[str, Any]:
    """Read and check one file."""
    if path.stem in BUILT_IN or not FILE_NAME.fullmatch(path.stem):
        raise DesignError(
            "the file name needs lower case letters, digits and hyphens, and must not be taken"
        )
    try:
        if path.stat().st_size > MAX_BYTES:
            raise DesignError("the file is too large")
        return parse_design(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as err:
        raise DesignError("cannot be read") from err


def read_designs(*folders: Path) -> dict[str, dict[str, Any]]:
    """Return all designs of the folders, and the reason for each that is not allowed.

    The same file name in a later folder replaces the earlier one, also with its mistake:
    whoever changes an own design has to see why it is not shown.
    """
    designs: dict[str, Any] = {}
    errors: dict[str, str] = {}
    for path in (path for folder in folders for path in sorted(folder.glob("*.json"))):
        designs.pop(path.stem, None)
        errors.pop(path.stem, None)
        try:
            designs[path.stem] = read_design(path)
        except DesignError as err:
            errors[path.stem] = str(err)
    return {"designs": designs, "errors": errors}


def create_own_folder(folder: Path) -> None:
    """Create the folder for the designs of the user, so nobody has to do it by hand."""
    with suppress(OSError):  # read-only configuration: everything else still works
        folder.mkdir(parents=True, exist_ok=True)


def remove_own_folder(folder: Path) -> None:
    """Remove the folder if it is empty; designs of the user stay."""
    with suppress(OSError):
        folder.rmdir()
        folder.parent.rmdir()
