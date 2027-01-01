"""Translations: what a contributed language file may contain.

A language consists of ``translations/<language>.json`` (settings and sensors) and
``frontend/texts/<language>.json`` (sidebar and cards). Missing texts appear in English;
German and English have to be complete.
"""

from collections.abc import Iterator
import json
from pathlib import Path
import re

import pytest

from custom_components.smart_battery_planner import const

BASE = Path(const.__file__).parent
FOLDERS = {"settings": BASE / "translations", "texts": BASE / "frontend" / "texts"}
FILES = [(kind, path) for kind, folder in FOLDERS.items() for path in sorted(folder.iterdir())]
COMPLETE = ("de", "en")
PLACEHOLDER = re.compile(r"\{(\w+)\}")
# Markup, script addresses, and web addresses the English text does not have.
CODE = re.compile(r"[<>]|javascript:|data:|&#?\w+;|\$\{", re.IGNORECASE)
ADDRESS = re.compile(r"(?:https?:)?//[^\s)\"']+|www\.[^\s)\"']+", re.IGNORECASE)


def flat(node: object, path: str = "") -> Iterator[tuple[str, object]]:
    """Every text with its place."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from flat(value, f"{path}.{key}" if path else key)
    else:
        yield path, node


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """An object in which no name appears twice."""
    found = dict(pairs)
    if len(found) < len(pairs):
        names = [name for name, _ in pairs]
        raise ValueError(f"twice: {sorted({n for n in names if names.count(n) > 1})}")
    return found


def text_problems(text: object, original: str) -> Iterator[str]:
    """What is wrong with one translated text."""
    if not isinstance(text, str) or not text.strip():
        yield "has to be a text; leave it out if it is not translated"
        return
    wanted, used = (set(PLACEHOLDER.findall(t)) for t in (original, text))
    if wanted != used:
        yield f"placeholders {sorted(used)} instead of {sorted(wanted)}"
    if text.count("{") != text.count("}"):
        yield "a curly bracket is missing"
    if CODE.search(text) and not CODE.search(original):
        yield "contains code"
    if strange := set(ADDRESS.findall(text)) - set(ADDRESS.findall(original)):
        yield f"other web address {sorted(strange)}"


def problems(own: dict, english: dict, complete: bool) -> list[str]:
    """What is wrong with a language file, in words its author understands."""
    known, given = dict(flat(english)), dict(flat(own))
    found = [f"{place}: unknown, please remove it" for place in given if place not in known]
    for place in known.keys() & given.keys():
        found += [f"{place}: {p}" for p in text_problems(given[place], str(known[place]))]
    if complete:
        found += [f"{place}: missing" for place in known if place not in given]
    return sorted(found)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


@pytest.mark.parametrize(("kind", "path"), FILES, ids=lambda v: getattr(v, "stem", v))
def test_language_file(kind: str, path: Path) -> None:
    assert re.fullmatch(r"[a-z]{2,3}(-[A-Za-z0-9]{2,4})?\.json", path.name), "name of the language"
    english = _load(FOLDERS[kind] / "en.json")
    found = problems(_load(path), english, path.stem in COMPLETE)
    assert not found, f"{path.relative_to(BASE)}:\n" + "\n".join(found)


def test_german_and_english_are_there() -> None:
    for folder in FOLDERS.values():
        assert set(COMPLETE) <= {path.stem for path in folder.iterdir()}


@pytest.mark.parametrize(
    ("own", "hint"),
    [
        ({"a": "Ja", "x": "?"}, "x: unknown"),
        ({"b": "ab"}, "placeholders [] instead of ['at']"),
        ({"b": "um {at} {at"}, "bracket"),
        ({"b": "um {zeit}"}, "['zeit'] instead of ['at']"),
        ({"a": "<b>Ja</b>"}, "code"),
        ({"a": "Ja https://example.com"}, "other web address"),
        ({"a": ""}, "has to be a text"),
        ({"c": "Ja"}, "c: unknown"),
    ],
)
def test_problems_are_found(own: dict, hint: str) -> None:
    english = {"a": "Yes", "b": "at {at}", "c": {"d": "No"}}
    assert any(hint in line for line in problems(own, english, complete=False))


def test_missing_texts_are_only_allowed_in_new_languages() -> None:
    english = {"a": "Yes", "c": {"d": "No"}}
    assert problems({"a": "Oui"}, english, complete=False) == []
    assert problems({"a": "Ja"}, english, complete=True) == ["c.d: missing"]
    with pytest.raises(ValueError, match="twice"):
        json.loads('{"a": "1", "a": "2"}', object_pairs_hook=unique)


def _sources() -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in (BASE / "frontend").glob("*.js")}


def test_texts_are_escaped() -> None:
    """A text never goes into a tag or an attribute as it is."""
    raw = re.compile(r"""(?:>|="|\)\})\$\{(?:t|this\._t)\.[^}]*\}""")
    found = [f"{name}: {m}" for name, source in _sources().items() for m in raw.findall(source)]
    assert not found


def test_every_used_text_exists() -> None:
    """Texts read as ``t.name`` are in the English file."""
    english = _load(FOLDERS["texts"] / "en.json")
    files = {
        "panel": "panel",
        "plan_card": "card",
        "price_card": "price-card",
        "devices_card": "devices-card",
        "flow_card": "flow-card",
    }
    assert set(english) == set(files)
    sources = _sources()
    for section, name in files.items():
        source = sources[f"smart-battery-planner-{name}.js"]
        used = set(
            re.findall(
                r"(?:\b(?:esc|fill)\(t|this\._t|texts\(this\._hass\))\.([A-Za-z_]\w*)", source
            )
        )
        # ``t`` is sometimes one group of the texts: names at every level count.
        known = {name for place, _text in flat(english[section]) for name in place.split(".")}
        assert used <= known, section
