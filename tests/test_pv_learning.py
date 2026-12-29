"""PV forecast comparison, hourly correction and the load profile guard."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from custom_components.smart_battery_planner.pv_forecast import (
    PvForecastCorrector,
    hourly_energy,
    split_hourly,
    sum_hourly,
)
from custom_components.smart_battery_planner.pv_learning import (
    FACTOR_MAX,
    MIN_DAYS,
    PvLearning,
)
from custom_components.smart_battery_planner.sources import (
    LoadProfile,
    build_profile,
    merge_series,
)
from homeassistant.util import dt as dt_util


def _t0() -> datetime:
    """Midnight of 2026-11-02 in the test time zone."""
    return datetime(2026, 11, 2, tzinfo=dt_util.get_default_time_zone())


def _days(n: int) -> list[str]:
    return [(_t0() + timedelta(days=i)).date().isoformat() for i in range(n)]


def _learning(n: int, ratio: float, noon_ratio: float | None = None) -> PvLearning:
    learning = PvLearning()
    for day in _days(n):
        learning.record_forecast(day, {10: 0.2, 11: 0.4, 12: 0.5})
        noon = noon_ratio if noon_ratio is not None else ratio
        learning.record_actual(day, {10: 0.2 * ratio, 11: 0.4 * ratio, 12: 0.5 * noon})
    return learning


def test_needs_min_days_before_correcting() -> None:
    accuracy = _learning(MIN_DAYS - 1, 1.2).evaluate(_days(MIN_DAYS - 1))
    assert not accuracy.ready
    assert accuracy.factor(11) == 1.0
    assert round(accuracy.ratio, 2) == 1.2


def test_hourly_median_and_clamp() -> None:
    accuracy = _learning(10, 1.2, noon_ratio=3.0).evaluate(_days(10))
    assert accuracy.ready
    assert accuracy.factor(10) == 1.2
    assert accuracy.factor(12) == FACTOR_MAX
    assert accuracy.factor(15) == accuracy.overall


def test_median_ignores_single_outlier_days() -> None:
    learning = _learning(9, 1.0)
    day = _days(10)[-1]
    learning.record_forecast(day, {10: 0.2, 11: 0.4, 12: 0.5})
    learning.record_actual(day, {10: 0.05, 11: 0.1, 12: 0.1})  # cloudy surprise
    assert learning.evaluate(_days(10)).factor(11) == 1.0


def test_gap_days_and_full_battery_hours_are_skipped() -> None:
    learning = _learning(8, 1.0)
    gap, full = _days(10)[8:]
    learning.record_forecast(gap, {11: 0.4})
    learning.record_actual(gap, {11: 0.0})  # device offline all day
    learning.record_forecast(full, {11: 0.4, 12: 0.5})
    learning.record_actual(full, {11: 0.4, 12: 0.1})
    learning.exclude(full, 12)  # battery full, production curtailed
    accuracy = learning.evaluate(_days(10))
    assert accuracy.days == 9
    assert accuracy.factor(12) == 1.0


def test_first_forecast_of_the_day_is_kept_and_roundtrip() -> None:
    learning = PvLearning()
    learning.record_forecast("2026-11-02", {11: 0.4})
    learning.record_forecast("2026-11-02", {11: 0.9, 12: 0.5})
    assert learning.forecast["2026-11-02"] == {"11": 0.4, "12": 0.5}
    learning.exclude("2026-11-02", 12)
    learning.exclude("2026-11-02", 12)
    restored = PvLearning.from_dict(learning.as_dict())
    assert restored.excluded == {"2026-11-02": [12]}
    assert restored.needs_actual("2026-11-02")
    restored.prune(set())
    assert not restored.forecast


def test_split_hourly_and_hourly_energy() -> None:
    series = [
        (_t0() + timedelta(hours=10, minutes=30), _t0() + timedelta(hours=11, minutes=30), 1.0)
    ]
    parts = split_hourly(series)
    assert [round(p[2], 3) for p in parts] == [0.5, 0.5]
    assert hourly_energy(series, "2026-11-02") == {10: 0.5, 11: 0.5}


def test_correct_applies_manual_and_learned_factor() -> None:
    corrector = PvForecastCorrector(None, {"pv_forecast_factor": 0.5})  # type: ignore[arg-type]
    raw = [(_t0() + timedelta(hours=11), _t0() + timedelta(hours=12), 0.4)]
    assert corrector.correct(raw)[0][2] == 0.2
    corrector.learning = _learning(10, 1.5)
    corrector.evaluate("2026-12-31")
    assert corrector.active
    assert round(corrector.correct(raw)[0][2], 3) == 0.3
    corrector.options["pv_forecast_learning"] = False
    assert corrector.correct(raw)[0][2] == 0.2


def test_observe_excludes_full_or_unmeasured_hours() -> None:
    corrector = PvForecastCorrector(None, {"pv_production_entity": ["sensor.pv"]})  # type: ignore[arg-type]
    now = _t0() + timedelta(hours=11, minutes=10)
    raw = [(_t0() + timedelta(hours=11), _t0() + timedelta(hours=12), 0.4)]
    corrector.observe(raw, now, full=False, measured=True)
    corrector.observe(raw, now, full=True, measured=True)
    assert corrector.learning.forecast["2026-11-02"] == {"11": 0.4}
    assert corrector.learning.excluded["2026-11-02"] == [11]


def test_manual_factor_does_not_count_twice() -> None:
    """Half of the forecast panels are measured: with the factor 0.5 nothing is left to learn."""
    options = {"pv_production_entity": ["sensor.pv"], "pv_forecast_factor": 0.5}
    corrector = PvForecastCorrector(None, options)  # type: ignore[arg-type]
    now = _t0() + timedelta(hours=11, minutes=10)
    raw = [(_t0() + timedelta(hours=11), _t0() + timedelta(hours=12), 0.4)]
    corrector.observe(raw, now, full=False, measured=True)
    assert corrector.learning.forecast["2026-11-02"] == {"11": 0.2}
    assert corrector.as_dict()["factor"] == 0.5

    def loaded(data: dict[str, Any], factor: float) -> dict[str, dict[str, float]]:
        corrector.options["pv_forecast_factor"] = factor
        corrector.load(data)
        return corrector.learning.forecast

    stored = {k: v for k, v in corrector.as_dict().items() if k != "factor"}
    assert loaded(stored, 0.5) == {"2026-11-02": {"11": 0.1}}  # up to 2.0: without the factor
    stored["factor"] = 0.5
    assert loaded(stored, 0.5) == {"2026-11-02": {"11": 0.2}}
    assert loaded(stored, 1.0) == {"2026-11-02": {"11": 0.4}}  # changed by the user
    stored["factor"] = 0.0
    assert loaded(stored, 1.0) == {}


def test_sum_hourly_adds_entities() -> None:
    start = _t0() + timedelta(hours=11)
    stats = {
        "sensor.a": [{"start": start.timestamp(), "mean": 0.1}],
        "sensor.b": [{"start": start, "mean": 0.2}, {"start": start, "mean": None}],
    }
    assert round(sum_hourly(stats, "2026-11-02")[11], 3) == 0.3


def test_merge_series_sums_entries() -> None:
    a = [(_t0(), _t0() + timedelta(hours=1), 0.4)]
    b = [(_t0() + timedelta(minutes=30), _t0() + timedelta(hours=1, minutes=30), 0.2)]
    merged = merge_series([a, b])
    assert [round(m[2], 2) for m in merged] == [0.2, 0.3, 0.1]
    assert round(sum(m[2] for m in merged), 3) == 0.6


def test_profile_skips_hours_without_inverter_values() -> None:
    hour = _t0() + timedelta(hours=18)
    signs = {"sensor.grid": 1.0, "sensor.inverter": 1.0}
    stats = {
        "sensor.grid": [
            {"start": hour.timestamp(), "mean": 0.0},
            {"start": (hour + timedelta(days=1)).timestamp(), "mean": 0.05},
        ],
        "sensor.inverter": [{"start": (hour + timedelta(days=1)).timestamp(), "mean": 0.2}],
    }
    profile = build_profile(
        LoadProfile(0.16), stats, signs, "sensor.grid", _t0() + timedelta(days=3)
    )
    assert profile.hours_learned == 1
    assert round(profile.by_hour[18], 3) == 0.25
