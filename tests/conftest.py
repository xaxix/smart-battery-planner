"""Fixtures."""

import pytest

pytest_plugins = ["pytest_homeassistant_custom_component"]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """Enable custom integrations (recorder must start before hass)."""
    return


@pytest.fixture(autouse=True)
def submit_sections_like_the_frontend(monkeypatch):
    """Tests write flat answers; the frontend submits section fields nested.

    Nest them the same way before they reach the flow (only keys that live in a
    section are moved), so tests stay readable and exercise the real schema.
    """
    from custom_components.smart_battery_planner.schemas import (  # noqa: PLC0415
        FIELD_SECTIONS,
    )
    from homeassistant.config_entries import ConfigSubentryFlowManager  # noqa: PLC0415
    from homeassistant.data_entry_flow import FlowManager  # noqa: PLC0415

    original = FlowManager.async_configure

    async def configure(self, flow_id, user_input=None):
        devices = isinstance(self, ConfigSubentryFlowManager)  # sections of their own
        if (
            not devices
            and isinstance(user_input, dict)
            and any(k in FIELD_SECTIONS for k in user_input)
        ):
            nested: dict = {}
            for key, value in user_input.items():
                name = FIELD_SECTIONS.get(key)
                if name:
                    nested.setdefault(name, {})[key] = value
                else:
                    nested[key] = value
            user_input = nested
        return await original(self, flow_id, user_input)

    monkeypatch.setattr(FlowManager, "async_configure", configure)
