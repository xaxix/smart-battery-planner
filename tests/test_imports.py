"""The integration only imports what every Home Assistant installation provides.

Packages that Home Assistant merely happens to ship (e.g. voluptuous_serialize)
can disappear in a later release and break the setup (requirements: []).
"""

import ast
from pathlib import Path
import sys

import custom_components.smart_battery_planner as integration

ALLOWED = {"homeassistant", "voluptuous"} | set(sys.stdlib_module_names)


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_only_home_assistant_and_stdlib_imports() -> None:
    """Every module of the integration imports only allowed top-level packages."""
    root = Path(integration.__file__).parent
    offending = {
        f"{path.name}: {name}" for path in root.glob("*.py") for name in _imports(path) - ALLOWED
    }
    assert not offending, sorted(offending)
