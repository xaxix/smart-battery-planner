"""Price parsing tests."""

from datetime import UTC, datetime, timedelta

from custom_components.smart_battery_planner.sources import (
    apply_tariff,
    parse_price_attributes,
    unit_factor,
)


def test_unit_factor():
    assert unit_factor("EUR/kWh") == 1
    assert unit_factor("ct/kWh") == 0.01
    assert unit_factor("EUR/MWh") == 0.001
    assert unit_factor("öre/kWh") == 0.01


def test_parse_nordpool_custom_format():
    attrs = {
        "raw_today": [
            {
                "start": "2026-11-29T00:00:00+01:00",
                "end": "2026-11-29T01:00:00+01:00",
                "value": 25.0,
            },
            {
                "start": "2026-11-29T01:00:00+01:00",
                "end": "2026-11-29T02:00:00+01:00",
                "value": 20.0,
            },
        ],
        "raw_tomorrow": [],
        "today": [25.0, 20.0],
    }
    series = parse_price_attributes(attrs, 0.01)
    assert len(series) == 2
    assert series[0][2] == 0.25
    assert series[0][0] == datetime(2026, 11, 28, 23, 0, tzinfo=UTC)


def test_parse_epex_format_without_end():
    start = datetime(2026, 11, 29, 0, 0, tzinfo=UTC)
    attrs = {
        "data": [
            {
                "start_time": (start + timedelta(minutes=15 * i)).isoformat(),
                "price_per_kwh": 0.1 + i,
            }
            for i in range(3)
        ]
    }
    series = parse_price_attributes(attrs, 1)
    assert [s[1] - s[0] for s in series] == [timedelta(minutes=15)] * 3


def test_apply_tariff():
    start = datetime(2026, 11, 29, tzinfo=UTC)
    series = [(start, start + timedelta(hours=1), 0.10)]
    assert abs(apply_tariff(series, 15.0, 19.0)[0][2] - 0.25 * 1.19) < 1e-9
