"""Savings accounting and round-trip efficiency measurement.

Pure Python, serializable to a small JSON dict (persisted via ``Store``).

Savings model
-------------
Energy charged into the battery is put into two "pools" together with what it
cost: grid energy at the import price of that moment, PV energy at the feed-in
price (what it would have earned when exported). PV energy the house would have
used itself counts as grid energy, because the house imports that much more. When energy is discharged,
the house does not need to buy it at the current price. The saving is
``discharged_kwh * current_price - cost of the pool energy that was used``.
Pools are consumed proportionally and losses are taken into account through
the (measured) round-trip efficiency.

Efficiency model
----------------
Whenever the battery returns to a state of charge it already had, the stored
energy is the same as at that earlier moment. If enough energy went through
the battery in between, ``discharged / charged`` in that interval is a direct
measurement of the round-trip efficiency. The last samples are kept and the
median is used, which is robust against outliers.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, fields
from datetime import UTC, date, datetime
from statistics import median
from typing import Any, Protocol

from .standby import StandbyMeter

MIN_THROUGHPUT_FRACTION = 0.5  # of usable capacity, for an efficiency sample
MAX_SAMPLES = 10
# Planning uses the measured efficiency from this many samples on: the median of the
# most recent ones, so one unusual cycle (e.g. a slow discharge over two days with the
# devices' own consumption adding up) does not shift the plan on its own.
SAMPLES_NEEDED = 3
SAMPLES_WINDOW = 5
AHEAD_CAP = 3  # x capacity: booked ahead of a lagging counter at most
SOC_RISE = 0.015  # SoC rise that counts as charging (one 1 % step is jitter)
POOL_TOLERANCE = 0.15  # of capacity: pools may exceed the SoC content by this much
MIN_VALID_EFFICIENCY = 0.5
MAX_VALID_EFFICIENCY = 1.0
# AC measurement: PV energy may be at most this share of the charged energy.
PV_MAX_SHARE = 0.1


class CounterWatch:
    """When an energy counter of the battery last changed, and the state of charge then."""

    def __init__(self) -> None:
        """Initialize."""
        self.value: float | None = None
        self.seen: tuple[datetime, float | None] | None = None

    def update(self, total: float | None, soc: float | None, now: datetime) -> None:
        """Note a change; the first value is none: cloud devices report their old total again."""
        if total is None or total == self.value:
            return
        if self.value is not None:
            self.seen = (now, soc)
        self.value = total

    def as_dict(self) -> dict[str, Any] | None:
        """Serialize."""
        if self.value is None:
            return None
        when, soc = self.seen or (None, None)
        return {"v": self.value, "t": when.isoformat() if when else None, "soc": soc}

    def restore(self, stored: dict[str, Any] | None) -> None:
        """Load the stored state."""
        if not stored or stored.get("v") is None:
            return
        self.value = float(stored["v"])
        if stored.get("t"):
            soc = stored.get("soc")
            self.seen = (datetime.fromisoformat(stored["t"]), None if soc is None else float(soc))


@dataclass(slots=True)
class EfficiencyEstimator:
    """Measure round-trip efficiency from energy counters and SoC."""

    anchors: dict[str, list[float]] = field(default_factory=dict)
    samples: list[float] = field(default_factory=list)
    # End (UTC timestamp), kWh charged and supplied of the latest samples. Samples from
    # before 2.2 have none, so this list can be shorter; both end with the same sample.
    details: list[list[float]] = field(default_factory=list)
    # How far the running cycle got towards the next sample (0..1).
    progress: float = 0.0

    @property
    def recent(self) -> list[float]:
        """The samples the value is taken from (the most recent ones)."""
        return self.samples[-SAMPLES_WINDOW:]

    @property
    def value(self) -> float | None:
        """Median of the most recent samples (0..1), also while still measuring."""
        return median(self.recent) if self.samples else None

    @property
    def planning_value(self) -> float | None:
        """The measured value once there are enough samples to plan with it."""
        return self.value if len(self.samples) >= SAMPLES_NEEDED else None

    def update(
        self,
        soc_percent: float,
        charged_total: float,
        discharged_total: float,
        usable_kwh: float,
        pv_total: float | None = None,
    ) -> float | None:
        """Feed new readings; return a new sample if one was completed.

        ``pv_total``: PV energy so far, for measurements on the AC side - a sample
        is only valid while PV hardly contributed (it would charge the battery
        unmeasured or pass through the inverter).
        """
        key = str(round(soc_percent))
        current = [charged_total, discharged_total]
        if pv_total is not None:
            current.append(pv_total)
        threshold = max(0.05, usable_kwh * MIN_THROUGHPUT_FRACTION)
        anchor = self.anchors.get(key)
        if anchor is None or len(anchor) != len(current):
            self.anchors[key] = current
            self.progress = self._progress(current, threshold)
            return None
        energy_in = charged_total - anchor[0]
        energy_out = discharged_total - anchor[1]
        if energy_in < 0 or energy_out < 0:
            # Counter reset: start over.
            self.anchors = {key: current}
            self.progress = 0.0
            return None
        if energy_in < threshold or energy_out < threshold:
            self.progress = self._progress(current, threshold)
            return None
        # Every anchor shares this interval; start fresh to keep samples independent.
        self.anchors = {key: current}
        self.progress = 0.0
        if pv_total is not None and pv_total - anchor[2] > PV_MAX_SHARE * energy_in:
            return None  # PV distorted this cycle
        sample = energy_out / energy_in
        if not MIN_VALID_EFFICIENCY <= sample <= MAX_VALID_EFFICIENCY:
            return None
        self.samples.append(round(sample, 4))
        del self.samples[:-MAX_SAMPLES]
        end = int(datetime.now(UTC).timestamp())
        self.details.append([end, round(energy_in, 3), round(energy_out, 3)])
        del self.details[:-MAX_SAMPLES]
        return sample

    def _progress(self, current: list[float], threshold: float) -> float:
        """Share of the throughput needed for a sample, best of all anchors.

        A sample also needs the battery back at the anchor's state of charge, so
        100 % means: waiting for that state of charge.
        """
        best = 0.0
        for anchor in self.anchors.values():
            if len(anchor) == len(current):
                done = min(current[0] - anchor[0], current[1] - anchor[1])
                best = max(best, done / threshold)
        return round(min(1.0, best), 2)


@dataclass(slots=True)
class SavingsTracker:
    """Track what the battery saved, split into grid arbitrage and PV."""

    last_charged: float | None = None
    last_discharged: float | None = None
    last_grid_charged: float | None = None
    grid_pool_kwh: float = 0.0
    grid_pool_cost: float = 0.0
    pv_pool_kwh: float = 0.0
    pv_pool_cost: float = 0.0
    savings_grid: float = 0.0
    savings_pv: float = 0.0
    savings_today: float = 0.0
    today: str | None = None
    charged_grid_kwh: float = 0.0
    charged_pv_kwh: float = 0.0
    discharged_kwh: float = 0.0
    grid_charge_cost: float = 0.0
    # Grid energy booked before the battery's own counter showed it (cloud counters
    # may update rarely, e.g. once a day); settled when that counter catches up.
    ahead_kwh: float = 0.0
    savings_since: str | None = None  # ISO time the savings started counting (last reset)
    # Discharge booked from the falling state of charge while the battery's
    # discharge counter stood still; settled when that counter catches up.
    out_ahead_kwh: float = 0.0
    last_soc_value: float | None = None
    # The battery's counter was unavailable and what was booked meanwhile (above) is
    # not settled yet.
    bridged_charge: bool = False
    bridged_discharge: bool = False
    # 1: efficiency anchors are only taken with fresh counters (older ones are dropped)
    anchors_version: int = 0
    initialized: bool = False
    # Energy measured on the AC side (smart plugs): charged in, battery out, PV (kWh).
    # "Out" also holds the measured standby consumption, so the efficiency leaves it out.
    ac_totals: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    efficiency: EfficiencyEstimator = field(default_factory=EfficiencyEstimator)
    standby: StandbyMeter = field(default_factory=StandbyMeter)

    @property
    def savings_total(self) -> float:
        """Total savings."""
        return self.savings_grid + self.savings_pv

    @property
    def stored_energy_cost(self) -> float | None:
        """Average cost per kWh of the energy currently in the battery."""
        total = self.grid_pool_kwh + self.pv_pool_kwh
        if total <= 1e-6:
            return None
        return (self.grid_pool_cost + self.pv_pool_cost) / total

    def update(
        self,
        *,
        today: date,
        charged_total: float | None,
        discharged_total: float | None,
        grid_charged_total: float | None,
        grid_charging_active: bool,
        price: float | None,
        feed_in_price: float,
        efficiency: float,
        soc: float | None,
        capacity_kwh: float,
        min_soc: float,
        counters_fresh: bool = True,
        ac_efficiency: bool = False,
        import_share: float | None = None,
        bridge: bool = False,
        measured_charge: tuple[float, float] | None = None,
    ) -> None:
        """Process new counter readings (kWh totals).

        ``counters_fresh``: the battery counters changed recently - only then do
        they belong to the current state of charge (efficiency measurement).
        ``ac_efficiency``: measure the efficiency from the AC totals (smart plugs)
        instead of the battery counters.
        ``import_share``: measured share (0..1) of the charged energy that the grid
        supplied; used without a counter for grid charging.
        ``bridge``: the battery has counters. While they are unavailable (cloud
        offline), go on with the grid charge counter or ``measured_charge`` (kWh from
        grid and PV since the last update) and the state of charge.
        """
        self._roll_day(today)
        self._measure_efficiency(
            soc,
            charged_total,
            discharged_total,
            capacity_kwh,
            ac=ac_efficiency,
            fresh=counters_fresh,
        )
        if bridge and self.initialized and None in (charged_total, discharged_total):
            counters_fresh = False
            charged_total, discharged_total = self._bridge(charged_total, discharged_total)
        if charged_total is None or discharged_total is None:
            return
        if not self.initialized:
            self._initialize(charged_total, discharged_total, grid_charged_total)
            self._seed_pool(soc, price, capacity_kwh, min_soc)
            return

        grid_part, pv_part = self._charged_now(
            charged_total,
            grid_charged_total,
            grid_charging_active,
            capacity_kwh,
            import_share,
            measured_charge,
        )
        if grid_part > 0 or pv_part > 0:
            self._charge(grid_part, pv_part, price, feed_in_price)
        d_discharge = self._counted_discharge(discharged_total, capacity_kwh)
        self.last_discharged = discharged_total
        d_discharge = self._discharged_now(d_discharge, soc, counters_fresh, capacity_kwh)
        if d_discharge > 0 and price is not None:
            self._discharge(d_discharge, price, max(0.3, min(1.0, efficiency)))

        content = self._content(soc, capacity_kwh, min_soc)
        self._limit_pools(capacity_kwh, efficiency, content)
        self._fill_pools(content, efficiency, capacity_kwh, price, counters_fresh)
        if soc is not None and soc <= min_soc + 0.01:
            # Battery is empty: whatever is left in the pools is losses.
            self.grid_pool_kwh = self.grid_pool_cost = 0.0
            self.pv_pool_kwh = self.pv_pool_cost = 0.0

    def _bridge(
        self, charged: float | None, discharged: float | None
    ) -> tuple[float | None, float | None]:
        """Let missing counters stand still; what is booked meanwhile is settled later."""
        self.bridged_charge |= charged is None
        self.bridged_discharge |= discharged is None
        return (
            self.last_charged if charged is None else charged,
            self.last_discharged if discharged is None else discharged,
        )

    def _charged_now(
        self,
        total: float,
        grid_total: float | None,
        grid_active: bool,
        capacity_kwh: float,
        import_share: float | None,
        measured: tuple[float, float] | None,
    ) -> tuple[float, float]:
        """Charged energy since the last update as (from grid, from PV)."""
        d_grid: float | None = None
        if grid_total is not None:
            d_grid = self._delta(grid_total, self.last_grid_charged, capacity_kwh)
        d_charge, settled = self._counted_charge(total, capacity_kwh)
        self.last_charged = total
        self.last_grid_charged = grid_total
        if d_grid is None and measured is not None:
            self._book_ahead(sum(measured), capacity_kwh)
            return measured
        if settled and d_grid is None:
            d_grid = 0.0  # what was not measured during the outage is PV energy
        return self._split_charge(d_charge, d_grid, grid_active, capacity_kwh, import_share)

    def _counted_charge(self, total: float, capacity_kwh: float) -> tuple[float, bool]:
        """New energy on the charge counter; True if an outage was settled with it."""
        if not self.bridged_charge or total == self.last_charged:
            return self._delta(total, self.last_charged, capacity_kwh), False
        # First new value after an outage: the counter reports all of it at once.
        booked = self.ahead_kwh
        delta = self._delta(total, self.last_charged, capacity_kwh, booked)
        self.ahead_kwh, self.bridged_charge = 0.0, False
        return max(0.0, delta - booked), booked > 0

    def _counted_discharge(self, total: float, capacity_kwh: float) -> float:
        """New energy on the discharge counter, without what an outage already booked."""
        if not self.bridged_discharge or total == self.last_discharged:
            return self._delta(total, self.last_discharged, capacity_kwh)
        booked = self.out_ahead_kwh
        delta = self._delta(total, self.last_discharged, capacity_kwh, booked)
        self.out_ahead_kwh, self.bridged_discharge = 0.0, False
        return max(0.0, delta - booked)

    def _book_ahead(self, kwh: float, capacity_kwh: float) -> None:
        """Remember charged energy the battery's counter did not show yet."""
        self.ahead_kwh += kwh
        if not self.bridged_charge:  # an outage may last for days
            self.ahead_kwh = min(capacity_kwh * AHEAD_CAP, self.ahead_kwh)

    def _measure_efficiency(
        self,
        soc: float | None,
        charged_total: float | None,
        discharged_total: float | None,
        capacity_kwh: float,
        *,
        ac: bool,
        fresh: bool,
    ) -> None:
        """Feed the efficiency estimator from the AC totals or the battery counters."""
        if soc is None:
            return
        if ac:
            energy_in, energy_out, pv = self.ac_totals
            self.efficiency.update(soc * 100, energy_in, energy_out, capacity_kwh, pv)
        elif (
            fresh
            and self.initialized
            and charged_total is not None
            and discharged_total is not None
        ):
            self.efficiency.update(soc * 100, charged_total, discharged_total, capacity_kwh)

    def _split_charge(
        self,
        d_charge: float,
        d_grid: float | None,
        grid_active: bool,
        capacity_kwh: float,
        import_share: float | None = None,
    ) -> tuple[float, float]:
        """Charged energy of this update as (from grid, from PV)."""
        if d_grid is not None and d_grid > 0 and d_charge <= 1e-6:
            # The battery counter lags behind: book the measured grid energy now.
            self._book_ahead(d_grid, capacity_kwh)
            return d_grid, 0.0
        covered = min(d_charge, self.ahead_kwh)  # already booked from the grid counter
        self.ahead_kwh -= covered
        d_charge -= covered
        if d_charge <= 0:
            return 0.0, 0.0
        if d_grid is not None:
            grid = min(d_charge, d_grid)
        elif import_share is not None:
            grid = d_charge * import_share
        else:
            grid = d_charge if grid_active else 0.0
        return grid, d_charge - grid

    def _discharged_now(
        self, d_discharge: float, soc: float | None, fresh: bool, capacity_kwh: float
    ) -> float:
        """Discharged energy of this update; from the SoC while the counter lags."""
        drop = 0.0
        if soc is not None:
            ref = self.last_soc_value
            if ref is None or soc < ref or soc - ref >= SOC_RISE:
                # Falling: book the drop. Rising by a single step is jitter (99/100/99)
                # and must not book the same percent twice; a real charge rises more.
                drop = max(0.0, (ref or soc) - soc) * capacity_kwh
                self.last_soc_value = soc
        if d_discharge <= 1e-6 and not fresh and drop > 0:
            self.out_ahead_kwh += drop
            if not self.bridged_discharge:
                self.out_ahead_kwh = min(capacity_kwh * AHEAD_CAP, self.out_ahead_kwh)
            return drop
        covered = min(d_discharge, self.out_ahead_kwh)  # already booked from the SoC
        self.out_ahead_kwh -= covered
        return d_discharge - covered

    def reset_savings(self, since: str | None = None) -> None:
        """Start counting the savings from zero (energy statistics stay)."""
        self.savings_grid = self.savings_pv = self.savings_today = 0.0
        self.savings_since = since

    def _roll_day(self, today: date) -> None:
        day = today.isoformat()
        if self.today != day:
            self.today = day
            self.savings_today = 0.0

    def _seed_pool(
        self, soc: float | None, price: float | None, capacity_kwh: float, min_soc: float
    ) -> None:
        """Unknown history: value the current content at today's price (neutral)."""
        if soc is None or price is None:
            return
        content = max(0.0, (soc - min_soc) * capacity_kwh)
        self.grid_pool_kwh = content
        self.grid_pool_cost = content * price

    def _charge(
        self, grid_kwh: float, pv_kwh: float, price: float | None, feed_in_price: float
    ) -> None:
        """Put charged energy into the pools with what it cost."""
        if price is not None and grid_kwh > 0:
            self.grid_pool_kwh += grid_kwh
            self.grid_pool_cost += grid_kwh * price
            self.grid_charge_cost += grid_kwh * price
        self.charged_grid_kwh += grid_kwh
        self.pv_pool_kwh += pv_kwh
        self.pv_pool_cost += pv_kwh * feed_in_price
        self.charged_pv_kwh += pv_kwh

    def _initialize(self, charged: float, discharged: float, grid_charged: float | None) -> None:
        self.last_charged = charged
        self.last_discharged = discharged
        self.last_grid_charged = grid_charged
        self.initialized = True

    @staticmethod
    def _delta(value: float, last: float | None, capacity_kwh: float, booked: float = 0.0) -> float:
        if last is None:
            return 0.0
        delta = value - last
        # Counter reset or implausible jump (sensor glitch): ignore.
        if delta < 0 or delta > max(5.0, capacity_kwh * 3) + booked:
            return 0.0
        return delta

    def _discharge(self, energy_out: float, price: float, efficiency: float) -> None:
        self.discharged_kwh += energy_out
        needed_in = energy_out / efficiency
        pool_total = self.grid_pool_kwh + self.pv_pool_kwh
        if pool_total <= 1e-9:
            # No known origin (e.g. pools were reset): treat like PV energy.
            saving = energy_out * price
            self.savings_pv += saving
            self.savings_today += saving
            return
        take = min(1.0, needed_in / pool_total)
        grid_share = self.grid_pool_kwh / pool_total
        cost_grid = self.grid_pool_cost * take
        cost_pv = self.pv_pool_cost * take
        self.grid_pool_kwh -= self.grid_pool_kwh * take
        self.grid_pool_cost -= cost_grid
        self.pv_pool_kwh -= self.pv_pool_kwh * take
        self.pv_pool_cost -= cost_pv
        value = energy_out * price
        saving_grid = value * grid_share - cost_grid
        saving_pv = value * (1 - grid_share) - cost_pv
        self.savings_grid += saving_grid
        self.savings_pv += saving_pv
        self.savings_today += saving_grid + saving_pv

    @staticmethod
    def _content(soc: float | None, capacity_kwh: float, min_soc: float) -> float | None:
        """Usable energy in the battery now (kWh), if the SoC is known."""
        return None if soc is None else max(0.0, (soc - min_soc) * capacity_kwh)

    def _limit_pools(self, capacity_kwh: float, efficiency: float, content: float | None) -> None:
        """Keep the pools within what the battery can hold - and what the SoC says it holds.

        Missed counter updates would otherwise leave energy in the pools that is
        long gone, and the cost of stored energy would stay at an old value.
        """
        limit = capacity_kwh / max(0.5, efficiency) ** 0.5
        if content is not None:
            limit = min(
                limit, content / max(0.5, efficiency) ** 0.5 + capacity_kwh * POOL_TOLERANCE
            )
        total = self.grid_pool_kwh + self.pv_pool_kwh
        if total > limit > 0:
            factor = limit / total
            self.grid_pool_kwh *= factor
            self.grid_pool_cost *= factor
            self.pv_pool_kwh *= factor
            self.pv_pool_cost *= factor

    def _fill_pools(
        self,
        content: float | None,
        efficiency: float,
        capacity_kwh: float,
        price: float | None,
        fresh: bool,
    ) -> None:
        """Energy in the battery that no counter reported: value it at today's price.

        Happens when charging was missed (e.g. before a lagging counter was
        handled). Like the very first start, the unknown energy is valued neutrally
        at the current price; a counter that reports it later is settled with it.
        """
        if content is None or price is None:
            return
        missing = content / max(0.5, efficiency) ** 0.5 - (self.grid_pool_kwh + self.pv_pool_kwh)
        if missing <= capacity_kwh * POOL_TOLERANCE:
            return
        self.grid_pool_kwh += missing
        self.grid_pool_cost += missing * price
        if not fresh:
            self._book_ahead(missing, capacity_kwh)

    def add_ac(self, energy_in: float, energy_out: float, pv: float) -> None:
        """Add energy measured on the AC side (kWh)."""
        self.ac_totals = [
            round(total + delta, 6)
            for total, delta in zip(self.ac_totals, (energy_in, energy_out, pv), strict=True)
        ]

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> SavingsTracker:
        """Deserialize, tolerating missing or unknown keys."""
        if not data:
            return cls()
        eff_data = data.get("efficiency") or {}
        known = {k: v for k, v in data.items() if k in {f.name for f in fields(cls)}}
        fresh_anchors = int(data.get("anchors_version", 0)) >= 1
        known["efficiency"] = EfficiencyEstimator(
            # Anchors of older versions may hold counter values of hours ago.
            anchors=dict(eff_data.get("anchors", {})) if fresh_anchors else {},
            samples=list(eff_data.get("samples", [])),
            details=list(eff_data.get("details", [])),
            progress=float(eff_data.get("progress", 0.0)) if fresh_anchors else 0.0,
        )
        known["anchors_version"] = 1
        known["standby"] = StandbyMeter.from_dict(data.get("standby"))
        return cls(**known)


class _PlanSlot(Protocol):
    """The fields of a planned slot used by the projection."""

    price: float
    soc_end: float
    battery_in_kwh: float
    battery_out_kwh: float
    load_kwh: float
    pv_kwh: float
    feed_in: float | None


def _average(kwh: float, cost: float) -> float | None:
    return cost / kwh if kwh > 1e-6 else None


def usable_cost(cost: float | None, efficiency: float, cycle_cost: float) -> float | None:
    """What a kWh taken out of the battery costs: purchase price, losses and wear.

    The pools hold the price paid per kWh charged; of every charged kWh only the
    round-trip efficiency comes back, and each discharged kWh wears the battery.
    Shown to users, so a price above it means discharging saves money.
    """
    if cost is None:
        return None
    return cost / max(0.3, min(1.0, efficiency)) + cycle_cost


def project_stored_cost(
    tracker: SavingsTracker,
    slots: Sequence[_PlanSlot],
    *,
    feed_in_price: float,
    efficiency: float,
    min_soc: float,
) -> list[float | None]:
    """Average cost per kWh of the stored energy along the plan.

    Same model as the savings tracker: grid energy costs the price when it is
    charged, PV energy the feed-in price; discharging takes from the pool
    proportionally. Returns one value per slot start plus the plan end.
    """
    kwh = tracker.grid_pool_kwh + tracker.pv_pool_kwh
    cost = tracker.grid_pool_cost + tracker.pv_pool_cost
    efficiency = max(0.3, min(1.0, efficiency))
    values = [_average(kwh, cost)]
    for slot in slots:
        pv_part = min(slot.battery_in_kwh, max(0.0, slot.pv_kwh - slot.load_kwh))
        grid_part = slot.battery_in_kwh - pv_part
        kwh += slot.battery_in_kwh
        rate = feed_in_price if slot.feed_in is None else slot.feed_in
        cost += grid_part * slot.price + pv_part * rate
        if slot.soc_end <= min_soc + 0.01:
            kwh = cost = 0.0  # empty battery: the rest were losses
        elif slot.battery_out_kwh > 0 and kwh > 1e-9:
            # Energy of unknown origin (e.g. missed counter readings) can outlast
            # the tracked pool; keep its average until the battery is empty.
            average = cost / kwh
            kwh = max(1e-3, kwh - slot.battery_out_kwh / efficiency)
            cost = average * kwh
        values.append(_average(kwh, cost))
    return values
