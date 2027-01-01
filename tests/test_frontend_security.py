"""Guard the frontend files against HTML/CSS injection from card configuration.

Card options come from dashboard YAML that other users may edit; anything put into
innerHTML or an inline style must be escaped (esc) or converted (Number).
"""

from __future__ import annotations

from pathlib import Path
import re

import pytest

from custom_components.smart_battery_planner import const

FRONTEND = Path(const.__file__).parent / "frontend"
FILES = sorted(FRONTEND.glob("*.js"))
# A template placeholder that reads a card option, e.g. ${this._config.title}.
CONFIG_PLACEHOLDER = re.compile(r"\$\{[^}]*\b(?:cfg|_config|config)\.\w+[^}]*\}")
SAFE_WRAPPERS = ("esc(", "Number(")
# Calls that put text into textContent, not HTML.
TEXT_SINKS = ("_empty(",)


def test_frontend_files_found() -> None:
    assert len(FILES) >= 4


# The loader of the texts only fetches them; it writes nothing into the page.
WRITES_HTML = [path for path in FILES if "innerHTML" in path.read_text(encoding="utf-8")]


@pytest.mark.parametrize("path", WRITES_HTML, ids=lambda p: p.name)
def test_defines_escape_helper(path: Path) -> None:
    assert re.search(r"\bconst esc\s*=", path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_config_values_escaped(path: Path) -> None:
    unsafe = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if any(sink in line for sink in TEXT_SINKS):
            continue
        for match in CONFIG_PLACEHOLDER.finditer(line):
            if not any(wrapper in match.group(0) for wrapper in SAFE_WRAPPERS):
                unsafe.append(f"{path.name}:{number}: {match.group(0)}")
    assert not unsafe, "Unescaped card option in HTML: " + ", ".join(unsafe)


def test_card_colors_validated() -> None:
    source = (FRONTEND / "smart-battery-planner-card.js").read_text(encoding="utf-8")
    body = source.split("function cssColor", 1)[1].split("\n}\n", 1)[0]
    assert "SAFE_COLOR.test" in body
    assert 'CSS.supports("color"' in body


def test_cards_only_take_the_sensor_of_the_planner() -> None:
    """Other integrations have a "forecast" attribute as well: only the shared lookup decides."""
    for kind in ("card", "devices-card", "flow-card", "price-card"):
        code = (FRONTEND / f"smart-battery-planner-{kind}.js").read_text(encoding="utf-8")
        assert "Texts.findPlanner(hass)" in code and "Texts.hasPlan(state)" in code
        assert "forecast !== undefined" not in code and "forecast === undefined" not in code
