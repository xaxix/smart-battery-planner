"""Names Home Assistant shows without translating them: sidebar entry and new devices.

They come from the texts of the sidebar (``frontend/texts/<language>.json``), in the
language of the server; without a file for it in English.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import json
import logging
from pathlib import Path
from typing import Any, Final

from homeassistant.core import HomeAssistant

from .const import DOMAIN, SUBENTRY_BATTERY, SUBENTRY_INVERTER, SUBENTRY_METER, SUBENTRY_PV

_LOGGER = logging.getLogger(__name__)
TEXTS_DIR: Final = Path(__file__).parent / "frontend" / "texts"
DATA_NAMES: Final = f"{DOMAIN}_names"


@dataclass(slots=True, frozen=True)
class Names:
    """Names in the language of the server."""

    sidebar: str = "Battery planner"
    devices: Mapping[str, str] = field(
        default_factory=lambda: {
            SUBENTRY_BATTERY: "Battery",
            SUBENTRY_INVERTER: "Inverter",
            SUBENTRY_PV: "PV system",
            SUBENTRY_METER: "Grid meter",
        }
    )


def _text(own: Any, english: str) -> str:
    return own if isinstance(own, str) and own else english


def read_names(language: str) -> Names:
    """Names of a language ("pt-BR" falls back to "pt"), English where it has none."""
    english = Names()
    for code in dict.fromkeys((language, language.split("-", maxsplit=1)[0])):
        path = TEXTS_DIR / f"{code}.json"
        if not code.replace("-", "").isalnum() or not path.is_file():
            continue
        try:
            panel = json.loads(path.read_text(encoding="utf-8"))["panel"]
            kinds = panel.get("system", {}).get("kinds", {})
            return Names(
                _text(panel.get("title"), english.sidebar),
                {kind: _text(kinds.get(kind), name) for kind, name in english.devices.items()},
            )
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
            _LOGGER.warning("Texts for the language %s could not be read: %s", code, err)
    return english


async def async_load(hass: HomeAssistant) -> None:
    """Read the names once per start."""
    language = str(hass.config.language or "en")
    hass.data[DATA_NAMES] = await hass.async_add_executor_job(read_names, language)


def names(hass: HomeAssistant) -> Names:
    """Names in the language of the server."""
    found: Names = hass.data.get(DATA_NAMES) or Names()
    return found
