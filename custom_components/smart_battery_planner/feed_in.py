"""Compensation for solar power fed into the grid, read from a sensor.

Contracts with changing amounts publish them like a dynamic tariff: the state is the
current amount, an attribute lists the known hours. Hours that are not known yet get the
amount of the same time a day earlier, else the mean of the known ones.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant, State

from .const import CONF_FEED_IN_ENTITY, CONF_FEED_IN_SOURCE, FeedInSource
from .sources import PriceSeries, current_price, parse_price_attributes, unit_factor

DAY: Final = timedelta(days=1)
KEEP: Final = 2 * DAY  # past hours are needed to guess the coming ones


@dataclass(slots=True, frozen=True)
class FeedIn:
    """Known amounts (currency/kWh)."""

    series: PriceSeries = field(default_factory=list)
    state: float | None = None  # the current amount, if the sensor shows one

    @property
    def until(self) -> datetime | None:
        """End of the last known hour."""
        return self.series[-1][1] if self.series else None

    def at(self, when: datetime) -> float | None:
        """Amount at a time; None if nothing at all is known."""
        for days in range(3):
            if (value := current_price(self.series, when - days * DAY)) is not None:
                return value
        if self.series:
            return sum(value for _start, _end, value in self.series) / len(self.series)
        return self.state

    def now(self, when: datetime) -> float | None:
        """Amount right now: the list, else what the sensor shows."""
        listed = current_price(self.series, when)
        if listed is not None:
            return listed
        return self.state if self.state is not None else self.at(when)


def uses_sensor(options: Mapping[str, Any]) -> bool:
    """The compensation comes from a sensor instead of a fixed amount."""
    return options.get(CONF_FEED_IN_SOURCE) == FeedInSource.SENSOR and bool(
        options.get(CONF_FEED_IN_ENTITY)
    )


def _number(state: State, factor: float) -> float | None:
    try:
        return float(state.state) * factor
    except ValueError:
        return None


def read(
    hass: HomeAssistant, options: Mapping[str, Any], before: FeedIn | None, now: datetime
) -> FeedIn | None:
    """Amounts of the sensor; None with a fixed amount.

    ``before``: what was known until now; it stays valid while the sensor is away.
    """
    if not uses_sensor(options):
        return None
    known = before.series if before else []
    state = hass.states.get(options[CONF_FEED_IN_ENTITY])
    fresh: PriceSeries = []
    value = None
    if state is not None:
        factor = unit_factor(state.attributes.get("unit_of_measurement"))
        fresh = parse_price_attributes(dict(state.attributes), factor)
        value = _number(state, factor)
    covered = fresh[0][0] if fresh else None
    past = [row for row in known if row[1] > now - KEEP and (covered is None or row[1] <= covered)]
    return FeedIn(past + fresh, value)
