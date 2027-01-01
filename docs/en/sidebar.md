# Sidebar “Battery planner”

**English** · [Deutsch](../de/sidebar.md) · [Back to the start page](../../README.md)

After the setup the entry **Battery planner** appears in the sidebar of Home Assistant (for administrators). If you have
set up several batteries, choose one at the top right.

**Contents:** [Overview](#overview) · [History & plan](#history--plan) · [Balance](#balance) ·
[Devices](#devices) · [Settings](#settings) · [Diagnosis](#diagnosis)

## Overview

Tiles show at a glance:

- **Action:** what the battery should do right now. **Mode:** what the planner may do. You switch the mode here; what each
  one means is explained under [Modes](entities.md#modes).
- **State of charge:** how full the battery is and where the value comes from.
- **Price now** and **Cost of stored energy:** what a kWh from the grid and a kWh from the battery cost right now. If the
  battery is cheaper, discharging saves money.
- **Savings today** and **total**.
- **Measured efficiency:** how much of the charged electricity comes out again.
- **PV forecast:** how well the forecast for your solar power has fitted lately. Both values need a few days; until then
  you see how far the measurement is.

Below is the [battery plan card](cards.md#battery-plan-card). The hatched areas show when the battery charged or
discharged today and when solar power went to the grid.

<p align="center"><img src="../../assets/panel-preview-en.png" alt="Overview in the sidebar: tiles with action, mode, state of charge, price, cost of stored energy, savings, efficiency and PV forecast, below them the chart" width="720"></p>

## History & plan

A table shows what the battery did and when, and what it will do next. Each row is a period with the same action:
start, end, state of charge, charged and discharged energy, average price and savings.

- **The past** comes from the history of Home Assistant (default: 10 days).
- **The plan** is below the line *Now*, with the **reason** – e.g. “Charge cheaply for the expensive hours from 18:00”.
- **Loss while holding:** while holding, the battery supplies nothing and saves its energy for later. The battery and
  the inverter use a few watts themselves during that time. Below the rows with *Hold* you see roughly what this costs
  or has cost: in kWh, in percent of a full battery and in money. With an empty battery or less than 0.01 kWh nothing
  is shown. The planner includes this loss in its decisions, you do not have to do anything.
  The value is an estimate, for past rows too: measured own consumption times duration. The state of charge in the
  same row may therefore have dropped a little more or less. If the value is missing everywhere, the planner is still
  measuring how much the battery and the inverter use themselves. This runs by itself and usually takes a few days.
  [Diagnosis](#diagnosis) shows how far the measurement is.
- **Household appliances** have rows of their own with start time, program and energy, and so does current and planned
  charging of the car. If an appliance only starts after midnight, choose *Next 2 days*.
- **Filter** by period, *Past* / *Plan* and action, **sort** with a click on any column.
- **Charging power:** the column shows the average power while charging from the grid. You notice right away if the
  battery charges more slowly than configured. *Show charging power* hides or shows it.

<p align="center"><img src="../../assets/panel-history-en.png" alt="History and plan: table with past rows, below the line Now the planned rows with their reasons; above it filters for period, past, plan and actions" width="720"></p>

> **Tip:** With *Only with energy flow* and a click on *Charged from PV* you see when the sun brought the most into the
> battery. If you want to see more than 10 days and know your way around the file `configuration.yaml`,
> increase `recorder: purge_keep_days` there.

## Balance

The balance shows how much the planning really brings. The box *What does the battery save you?* shows how much money
you saved. Click it to expand it. Then you also see the loss while holding (the battery supplies nothing but
uses a little power itself) and your electricity costs in six variants:

- **Without battery:** the house takes all power directly from grid and PV.
- **Battery without planning:** it only stores surplus solar power and supplies the house as soon as it can. Most
  batteries work this way out of the box.
- **Simple timer:** a simple automation as you might build it yourself. Every day it charges in the roughly two and a half
  cheapest hours (10 % of the day) and supplies nothing in the roughly seven cheapest hours (30 %). For a fair comparison
  it knows the solar power of the next 24 hours exactly.
- **Charged to 70 % every night** and **charged to 100 % every night:** the battery charges to this level in the cheapest
  hours of every night between 10 pm and 6 am, at most to your maximum state of charge. It keeps it until 6 am and then
  supplies the house. Whether sun is forecast does not matter.
- **With planning:** what really happened, measured at the grid meter.

Above the bars you read in words how the planning compares, also if a simpler variant would have been cheaper.
Of the two variants with a fixed level, the cheaper one is mentioned there.

The difference to the battery without planning is the **gain from planning**. In winter it comes almost only from
cheap charging from the grid, in summer also from saving solar power for the expensive evening hours.

<p align="center"><img src="../../assets/panel-balance-en.png" alt="Balance: electricity costs without battery, with a battery without planning, with a simple timer, charged to 70 % or 100 % every night and with planning as bars, below them the table per month" width="720"></p>

### What is compared?

- **Recalculated:** all variants except *With planning* never happened. The planner computes them from your measured consumption,
  the PV production and the same prices. For that the integration needs the *Inverter output power* and the *Battery
  AC charging power*, or with a hybrid inverter the *Battery power* instead.
- **Wear:** in all variants with a battery each kWh a battery supplies costs the *Minimum price advantage*. It
  stands for the wear. This way a variant that charges and discharges much more often gets no false advantage. The
  amounts are therefore a little higher than what you pay for the electricity.
- **Hours left out:** if a reading stood still for an hour or longer or the battery was not reachable, this time is left
  out. The number of compared hours is shown below the result.

### What would the recommendations have saved?

In the mode *Recommend only* the planner does not control your battery. *With planning* then only shows what happened
without its help, and these hours count in the box above. That is why this time has a box of its own. It shows what the electricity cost and roughly what it would
have cost if the battery had followed the recommendations. This way you see whether it pays off to let the planner take
control.

The planner writes every recommendation down the moment it gives it. Nothing is improved afterwards. There are no written
recommendations for the time before version 2.2, so the box starts from zero. The value is not exact: if the
battery had followed the recommendations, it would sometimes have been fuller or emptier, and the planner might have
recommended something else afterwards.

### The table per month

It shows how much was charged from grid and PV, discharged and fed into the grid, and how much the battery saved. The
values reach back to the setup of the integration. The savings are the same as on the tiles. They can differ from the
comparison above, especially if many hours are missing there.

The column **Loss while holding** estimates how much energy the battery and the inverter used themselves while the
battery was holding: in kWh, in percent of a full battery and in money. Example: 50 % means that half a battery charge
was lost over the whole month. You do not need to deduct this from the savings, it is already deducted there. As long as
it has not been measured how much the battery and the inverter use themselves, the column is missing. The measurement
runs by itself. It needs at least 12 hours in which the battery neither charges nor supplies power and the sun does not
shine, so it usually takes a few days. [Diagnosis](#diagnosis) shows how far it is.

**Several years:** all months since the setup are kept. As soon as there is more than one year, every year has a row of
its own with its total. The newest year shows its months right away, earlier years are collapsed. Click the year to show
or hide its months. The total of all years is at the very bottom.

**Changed a setting?** If you entered a larger battery, for example, the planner only recalculates the current year,
that is all months since January. Past years stay as they are. The button **“Recalculate balance”** recalculates
everything, past years included. They are then calculated as if you had always had the current settings. This cannot be
undone.

## Devices

<a id="appliances"></a>

Everything the planner works with, in three groups. On the right you see at once what is going on, for example “starts
21:30” or the current power. Click a device to see more or to change it.

- **[Household appliances](appliances.md#household-appliances):** status, current or planned start, expected energy and
  duration of the next run and the learned values per program. With ready-made templates (*blueprints*) they start at the
  cheapest time.
- **Your energy system:** battery, inverter, PV system and grid meter with their [fields](setup.md#all-fields). You only
  see what fits your device and save each device on its own.
- **[Large consumers](appliances.md#large-consumers):** heat pump and wallbox with their power and expected consumption of
  the next 24 hours.

<p align="center"><img src="../../assets/panel-appliances-en.png" alt="Devices: dishwasher, washing machine and dryer with start time or status at the top, below them links to the blueprints, then battery, inverter, PV system and grid meter with current values, heat pump and wallbox at the bottom" width="720"></p>

## Settings

What applies to the whole house: *Household consumption*, *Electricity price* and *Strategy* (every rule in a collapsible
block of its own). Battery, inverter, PV system and grid meter are changed under [Devices](#devices). Each section is saved
on its own; the planner then reloads with the new settings.

**Installation changed?** If you replaced a device, added a smart plug or set up a new integration, let the assistant
pre-fill the fields again: At the very bottom of the *Overview* click *Open assistant*, then *Configure → Installation
& assistant*. It searches for your readings and switches again; if you name devices under “Advanced settings”, only at
these. Nothing changes until you choose **Save** in the menu.

## Diagnosis

At the very top you see the **version** that is running. It is also part of the [short report](#short-report-for-the-forum). If your
browser or the app still shows parts of the old version after an update, for example old cards on the dashboard, a
hint appears below. Press **Reload page** then. If the hint stays, close the app or browser completely and open it
again.

The diagnosis answers **“Why doesn't the battery charge tonight?”** with the numbers of the current plan: the lowest
price, what a kWh from the battery would then cost and how much is needed in the expensive hours. It also checks the
setup, each time with a hint what you can change:

- Do all sensors deliver values, and is their history sufficient for learning? After a restart of Home Assistant it
  takes up to an hour for some devices until all values are there. Until then you only see a hint that the value is
  still to come. If it is still missing after that, a warning appears.
- Can the learned consumption be right?
- Do the power sensors of a hybrid inverter fit together?
- How much energy do the battery and the inverter use themselves, and what does it cost if the battery holds for a whole
  day?
- How are efficiency, stored energy, savings and PV forecast doing?

You can also reset the savings, the efficiency measurement and the PV forecast comparison there.

<p align="center"><img src="../../assets/panel-diagnose-en.png" alt="Diagnosis: explanation about charging from the grid and checks of state of charge, prices, sensors, learned consumption, efficiency, stored energy, history and PV forecast" width="720"></p>

### Short report for the forum

If you need help, start here: *Battery planner → Diagnosis →* near the bottom **Create short report**, then **Copy**. Then write
a reply in the
[forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
and paste the text there. You see it first and can check what it says: version, kind and size of your system, mode (e.g.
Automatic), which data is used, efficiency, warnings and how much you saved. It contains no names of sensors, devices,
people or places.

### Diagnostics file

If the short report is not enough, somebody in the forum will ask you for this detailed file:

*Battery planner → Diagnosis →* at the very bottom **Download diagnostics file**. Alternatively: *Settings → Devices &
services → Smart Battery Planner →* three dots of the entry *→ Download diagnostics*. It is the same file.

It contains your settings, the current plan, the learned values, the balance and the measured energy per power sensor of
the last 10 days. Your home at Tibber and whether somebody is at home are redacted. The names of your sensors and
your typical consumption per hour are included.

> **Tip:** Only send the file as a private message to the person who asks you for it.
