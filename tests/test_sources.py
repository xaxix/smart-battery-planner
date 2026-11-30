"""Price parsing tests."""

from datetime import UTC, datetime, timedelta

from custom_components.smart_battery_planner.planner import energy_in_window
from custom_components.smart_battery_planner.sources import (
    apply_tariff,
    energy_series,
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


def test_energy_series_forecast_solar_end_keyed():
    """Irregular, end-keyed timestamps (sunrise 07:43): gapless and not shifted."""
    day = datetime(2026, 11, 30, tzinfo=UTC)
    raw = [
        (7, 43, 0),
        (8, 0, 20),
        (9, 0, 150),
        (10, 0, 300),
        (11, 0, 320),
        (12, 0, 250),
        (16, 0, 30),
        (16, 21, 0),
    ]
    points = [(day + timedelta(hours=h, minutes=m), wh / 1000) for h, m, wh in raw]
    series = energy_series(points, end_keyed=True)
    # value keyed 10:00 belongs to 09:00-10:00
    assert (day + timedelta(hours=9), day + timedelta(hours=10), 0.3) in series
    # no holes between 08:00 and 12:00: every quarter has energy
    for q in range(16):
        start = day + timedelta(hours=8, minutes=15 * q)
        assert energy_in_window(series, start, start + timedelta(minutes=15)) > 0
    total = energy_in_window(series, day, day + timedelta(days=1))
    assert abs(total - sum(wh for *_, wh in raw) / 1000) < 1e-9


def test_energy_series_start_keyed():
    """Start-keyed half-hourly values (e.g. Solcast)."""
    day = datetime(2026, 11, 30, tzinfo=UTC)
    points = [(day + timedelta(minutes=30 * i), 0.1) for i in range(4)]
    series = energy_series(points, end_keyed=False)
    assert series[0] == (day, day + timedelta(minutes=30), 0.1)
    assert series[-1][1] == day + timedelta(hours=2)
