# Sidebar “Battery planner”

**English** · [Deutsch](../de/sidebar.md) · [Back to the start page](../../README.md)

After the setup the entry **Battery planner** appears in the sidebar of Home Assistant (for administrators). If you have
several instances, choose one at the top right.

**Contents:** [Overview](#overview) · [History & plan](#history--plan) · [Balance](#balance) ·
[Appliances](#appliances) · [Settings](#settings) · [Diagnosis](#diagnosis)

## Overview

Tiles show at a glance:

- **Action** and **Mode** – you can switch the mode right here.
- **State of charge** with its source.
- **Price now** and **Cost of stored energy** (per kWh taken out, losses included).
- **Savings today** and **total**.
- **Measured efficiency** and accuracy of the **PV forecast** – with the progress while it is still being measured.

Below is the [battery plan card](cards.md#battery-plan-card). The hatched areas show when the battery charged,
discharged or PV was fed in today.

<p align="center"><img src="../../assets/panel-preview-en.png" alt="Overview in the sidebar: tiles with action, mode, state of charge, price, cost of stored energy, savings, efficiency and PV forecast, below them the chart" width="720"></p>

## History & plan

A table shows what the battery did and when, and what it will do next. Each row is a period with the same action:
start, end, state of charge, charged and discharged energy, average price and savings.

- **The past** comes from the history of Home Assistant (default: 10 days).
- **The plan** is below the line *Now*, with the **reason** – e.g. “Charge cheaply for the expensive hours from 18:00”.
- **Household appliances** have rows of their own with start time, program and energy, and so does current and planned
  charging of the car. If an appliance only starts after midnight, choose *Next 2 days*.
- **Filter** by period, *Past* / *Plan* and action, **sort** with a click on any column.
- **Charging power:** the column shows the average power while charging from the grid. You notice right away if the
  battery charges more slowly than configured. *Show charging power* hides or shows it.

<p align="center"><img src="../../assets/panel-history-en.png" alt="History and plan: table with past rows, below the line Now the planned rows with their reasons; above it filters for period, past, plan and actions" width="720"></p>

> **Tip:** With *Only with energy flow* and a click on *Charged from PV* you see when the sun brought the most into the
> battery. For periods longer than 10 days, increase how long Home Assistant keeps its history
> (`recorder: purge_keep_days`).

## Balance

The balance shows how much the planning really brings. At the top are your electricity costs in four variants:

- **Without battery:** the house takes all power directly from grid and PV.
- **Battery without planning:** it only stores surplus solar power and supplies the house as soon as it can. Most
  batteries work this way out of the box.
- **Fixed rule:** a typical price automation. It charges from the grid in the cheapest 10 % of each day and does not
  discharge in the cheapest 30 %. It knows the solar power of the next 24 hours exactly.
- **With planning:** what really happened, measured at the grid meter.

The difference to the battery without planning is the **gain from planning**. In winter it comes almost only from
cheap charging from the grid, in summer also from saving solar power for the expensive evening hours.

<p align="center"><img src="../../assets/panel-balance-en.png" alt="Balance: electricity costs without battery, with a battery without planning, with a fixed rule and with planning as bars, below them the table per month" width="720"></p>

### What is compared?

- **Recalculated:** the first three variants are computed from your measured consumption, the PV production and the same
  prices. For that the integration needs the *Battery AC charging power* and the *Inverter output power*.
- **Wear:** in all variants each kWh a battery supplies costs the *Minimum price advantage*. A variant that cycles much
  more does not look better than it is.
- **Hours left out:** if a reading stood still for an hour or longer or the battery was not reachable, this time is left
  out. The number of compared hours is shown below the result.

### The table per month

It shows how much was charged from grid and PV, discharged and fed into the grid, and how much the battery saved. The
values reach back to the setup of the integration. The savings are the same as on the tiles. They can differ from the
comparison above, especially if many hours are missing there.

The integration calculates finished months only once. If you change a setting that affects the balance, it recalculates
everything. If old values in the long-term statistics were corrected, the button **“Recalculate balance”** resets the
stored months.

## Appliances

Your [household appliances](appliances.md#household-appliances) with their status, current or planned start, expected
energy and duration of the next run and the learned values per program. From here you get to *Add appliance* and to the
blueprints that start your appliances. Below are the [large consumers](appliances.md#large-consumers) with their power
and expected consumption of the next 24 hours.

<p align="center"><img src="../../assets/panel-appliances-en.png" alt="Appliances: dishwasher with planned start and learned energy per program, running washing machine and dryer, below them links to the blueprints as well as heat pump and wallbox with expected consumption" width="720"></p>

## Settings

All fields of the configuration, grouped by topic: *Battery*, *Charging from the grid*, *Discharging & inverter*,
*Operating mode of battery or inverter*, *Meter & consumption*, *PV & forecast*, *Electricity price* and *Strategy*.
The explanations and checks are the same as under *Configure*. Each section is saved on its own; the integration then
reloads with the new settings.

**Installation changed?** If you replaced a device, added a smart plug or set up a new integration, let the assistant
pre-fill the fields again: *Open assistant → Configure → Installation & assistant*. It only suggests entities of the
devices you name.

## Diagnosis

The diagnosis answers **“Why doesn't it charge tonight?”** with the numbers of the current plan: the lowest price, what
a kWh from the battery would then cost and how much is needed in the expensive hours. It also checks the setup, each
time with a hint what you can change:

- Do all sensors deliver values, and is their history sufficient for learning?
- Does the learned consumption look plausible?
- Do the power sensors of a hybrid inverter fit together?
- How are efficiency, stored energy, savings and PV forecast doing?

You can also start savings, efficiency measurement and PV forecast comparison anew there.

<p align="center"><img src="../../assets/panel-diagnose-en.png" alt="Diagnosis: explanation about charging from the grid and checks of state of charge, prices, sensors, learned consumption, efficiency, stored energy, history and PV forecast" width="720"></p>

### Diagnostics file

*Battery planner → Diagnosis →* at the very bottom **Download diagnostics file**. Alternatively: *Settings → Devices &
services → Smart Battery Planner →* three dots of the entry *→ Download diagnostics*.

It contains your settings, the current plan, the learned values, the balance and the measured energy per power sensor of
the last 10 days. The Tibber home and the helpers for presence and return are redacted. The names of your sensors and
your typical consumption per hour are included.

> **Tip:** Send the file as a private message in the forum.
