# How it is calculated

**English** · [Deutsch](../de/calculation.md) · [Back to the start page](../../README.md)

For everyone who wants to know the details. You do not need this page to use the integration.

**In short:** for all quarters of an hour with a known price the planner tries out whether charging, holding or discharging
is cheapest, and takes the sequence with the lowest electricity costs. It only charges from the grid if electricity is
more expensive later than now, storage losses included. It learns consumption, solar power and efficiency from your
readings.

## Planning

Technically this is dynamic programming over all price periods (15 or 60 min) and the state of charge in steps of 1 %.
For each period *Charge from grid*, *Hold* or *Discharge* is chosen so that the electricity costs over the whole time
are lowest. The battery only charges if `price now ÷ efficiency + minimum price advantage < price at which the energy
is needed later`.

Energy that is still in the battery at the end of the known prices keeps its value. For the following day the integration
estimates the prices from the same times of the previous day and calculates what the remaining energy saves there: the
first kWh replaces the most expensive hour, further ones cheaper hours, and more than the house needs is worth at most as
much as cheap recharging (idea from [Akkudoktor-EOS](https://github.com/Akkudoktor-EOS/EOS)). Because this is only an
estimate, it counts half (the other half at the lowest known price) and 2 ct less. Nothing is bought for it; the battery
is just not emptied unnecessarily before an expensive morning.

The plan is recalculated every 5 minutes, at every quarter of an hour and immediately when the state of charge is
available again after an outage.

**Charging and discharging power** are hard limits: per period only `power × duration` fits into the battery (15 min at
800 W = 0.2 kWh). If the cheapest window is not enough, the plan uses the next cheapest periods – as many as pay off after
losses.

**Cheap phases** (threshold, negative prices): the battery should be full at the end of the phase; the planner chooses the
cheapest periods for that.

**Holding:** with a PV production sensor the integration passes PV power through to the house up to its current demand; the
surplus charges the battery. With hybrid inverters PV power reaches the house by itself, and the discharge power of the
battery is set to 0 W.

**Very small amounts:** charging or discharging only starts from 2 % of the capacity. A full battery then does not switch
back and forth because of its standby loss, and an empty one not because of its last percent.

> **Tip:** Many batteries charge more slowly shortly before they are full (often from about 90 %). Then enter a realistic
> charging power or a slightly lower maximum state of charge, so that the plan matches the charging curve.

## Savings

Each charged kWh remembers what it cost: grid power the price while charging, PV power the feed-in compensation (default
0 ct, with a changing compensation the amount at that moment). Only the surplus that you would otherwise have fed in counts as PV power: if the house draws power from the grid
while charging, that part costs the current electricity price. With an energy counter for grid charging its value counts
instead. When the battery supplies energy, the house does not have to buy it at the current price. The savings are the
difference – storage losses included. They are shown separately for *cheap charging* and *PV*.

**In detail:** charged energy goes into a “pot” together with its cost. When discharging: `discharged kWh × current price −
cost of the energy used` (losses included). The pot is continuously matched with the state of charge, so that missed
counter readings do not distort the cost of the stored energy. If the battery updates its counters only rarely (some cloud
devices once a day), grid charging counts immediately through the counter for grid charging, and discharging through the
falling state of charge; when the battery's counter jumps later, this is offset.

## Learning the consumption

Household consumption = grid import − export + inverter output − AC charging power, from the hourly averages of the
history. Hours in which one of these values is missing are left out. [Large consumers](appliances.md#large-consumers) and
household appliances with an energy counter are taken out and forecast separately.

## Matching the PV forecast

The forecast of each hour is compared with the measured PV production. After 7 days with readings, the median of *measured
÷ forecast* of the last 4 weeks is applied per hour of the day (limited to 0.5–1.5). Hours with a full battery (the panels
are then throttled), hours without a reading and days on which almost nothing was measured do not count. If the deviation
stays below 70 % or above 130 %, a repair message appears.

## Measuring the efficiency

When the battery reaches a state of charge again, `discharged ÷ charged` in the time between gives the real round-trip
efficiency. With *Battery AC charging power* and *Inverter output power* the integration counts at the smart plugs itself
(output minus PV production; runs with considerable sun are skipped), otherwise it uses the energy counters of the
battery. The plan uses it from three measurements on, as the median of the last five – so a single unusual run does not
shift the plan on its own.

For hybrid inverters with *Battery power* the integration measures directly at the battery, also in the sun. What the
inverter loses while converting is usually not included.

## State of charge during connection losses

The main sensor applies as long as it has reported within the last 30 minutes. After that the sensor that reported
last applies. Without any current value the integration calculates the state of charge from the measured power for up
to 12 hours and matches it with the next real value. The sensor *State of charge (planning)* shows the value used; the
card draws its history from it.

**Without any state of charge** (e.g. after a restart while an empty battery is offline) the integration plans as if
the battery were empty. It keeps charging if that pays off – this wakes up many devices, and the next real value
replaces the assumption. Optionally (*Battery planner → Devices → Battery → Advanced settings → Wake up battery after
connection loss*) it briefly switches on grid charging after 10 minutes so that a battery that switched off when empty
reports its state – at most 3 times, 30 minutes apart.

## Safety and resources

The battery only charges from the grid when prices are available. When the integration is disabled, grid charging is
switched off. It only switches when something changes and with a minimum time in between. If prices are missing for more
than 3 hours, a repair message appears.

The integration only uses libraries that Home Assistant brings along. Planning runs in the background, the consumption
statistics are read once a day, states are saved with a delay, and the large plan attributes stay out of the database.
