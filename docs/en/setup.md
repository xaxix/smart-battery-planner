# Setup

**English** · [Deutsch](../de/setup.md) · [Back to the start page](../../README.md)

The assistant starts when you add the integration and leads you through five steps. Installation and the short
version are on the [start page](../../README.md#installation-and-setup).

**Contents:** [The steps](#the-steps) · [What goes where?](#what-goes-where) ·
[Notes on individual fields](#notes-on-individual-fields) · [Change it later](#change-it-later) ·
[All fields](#all-fields) · [Presence and vacation](#presence-and-vacation) · [Removal](#removal) ·
[Glossary](#glossary)

## The steps

### Your installation

First the assistant asks how your installation is built:

| Question | Used for |
|---|---|
| **How is the battery connected?** – power station with a micro inverter, hybrid inverter, battery with its own inverter, recommendations only | suitable defaults, e.g. zero export and a second state of charge sensor for a power station; with “recommendations only” the control stays empty |
| **Integration of the battery / the inverter / the grid meter** – choose from the integrations of your Home Assistant | suggestions come from these devices only |
| **Smart plug in front of the battery** | provides grid charging switch, AC charging power and the energy charged from the grid |
| **Smart plug at the inverter** | provides the inverter output power |

All questions are optional. The integration then looks for matching entities – by device type, unit and name – and
pre-fills all fields. You check the suggestions and add what is missing. Every field shows the expected unit and an
example. Settings you rarely need are in the collapsed section **“Advanced”** and start with sensible values.

### Battery

State of charge sensor, usable capacity, maximum charging and discharging power. The *usable* capacity is the energy
you can really take out (see the data sheet). Under “Advanced”: minimum and maximum state of charge, efficiency, and a
second state of charge sensor for devices that lose their connection.

### Electricity price

Tibber, Nord Pool or any price sensor with a forecast in its attributes. For pure day-ahead prices (Nord Pool, EPEX
Spot) enter grid fees/additional costs and VAT under “Advanced”, so that the prices match your tariff. Tibber already
delivers consumer prices.

### Battery control

Leave it empty if the integration should only plan and recommend. For automatic control enter the entities of your
battery:

- *Grid charging switch* or *Grid charging power* – so that the battery charges from the grid.
- *Discharge power* – how much the battery supplies to the house.
- *Mode selection* – an operating mode of the battery (e.g. “self use”, “force charge”). You then assign the matching
  option to each action.

[Recommended settings](devices.md) shows which entities fit for common devices.

### Measurement & forecast

Grid power (positive = import, negative = export), inverter output, PV production, energy counters of the battery and
the PV forecast.

That completes the setup. The rules under [Strategy](strategy.md) start with default values and can be adjusted later.

## What goes where?

The diagram shows a common installation: battery and inverter are connected through smart plugs, a power meter
measures at the main connection. Each number stands for a device; next to it you see which values it provides and which
field they belong in. If you do not have all devices, simply enter what you have.

<p align="center"><img src="../../assets/setup-en.svg" alt="Typical installation: 1 main meter provides the grid power; 2 smart plug in front of the battery provides grid charging switch, AC charging power and energy charged from the grid; 3 smart plug at the inverter provides the inverter output power; 4 battery provides state of charge, energy counters and charging power; 5 inverter provides PV production, discharge power, mode selection and second state of charge; 6 electricity tariff provides the price source; 7 PV forecast" width="900"></p>

## Notes on individual fields

### Find the right entity

In Home Assistant an *entity* is a single reading or switch, e.g. `sensor.battery_level`.

The assistant suggests matching entities – most accurately if you name the integrations and smart plugs in the first
step **Your installation**. To check: open *Settings → Devices & services → Entities* and search for the device. The
unit helps with the assignment:

| Field | Unit | How to recognize it |
|---|---|---|
| State of charge | % | value between 0 and 100, rises while charging |
| Grid power, inverter output, PV production | W or kW | changes all the time |
| Energy counters charged / discharged | kWh or Wh | only rises, never gets smaller |
| Charging power, discharge power (control) | W | an adjustable number (`number`) |
| Grid charging switch | – | `switch` with on/off |
| Mode selection | – | `select` with several options |

### Capacity and power

- **Usable capacity:** the energy you can take out of the battery according to the data sheet (e.g. 2.0 kWh). For
  several coupled batteries, the sum.
- **Max. grid charging power:** the power the battery charges with from the socket, or the charging power you set
  (e.g. 800 W).
- **Max. discharging power:** the most the battery or inverter supplies to the house (e.g. 800 W for a balcony solar
  system).

> **Tip:** If your battery charges more slowly shortly before it is full, enter a slightly lower maximum state of
> charge (under “Advanced”) – the plan then matches the real charging curve better.

### Grid power

The grid power measures the **whole household at the main meter**: positive when importing from the grid, negative when
exporting. If your meter provides import and export as two separate sensors, enter the import under *Grid power* and
the export under “Advanced” in *Grid export power*.

The integration learns the consumption from the long-term statistics of this sensor. Home Assistant keeps them for all
power sensors with a measurement state class – that covers almost all meter integrations.

### Smart plug in front of the battery

A smart plug in front of the charging input of the battery (e.g. Shelly Plug) is very useful and provides several
values at once (number 2 in the [diagram](#what-goes-where)):

| Value of the plug | Field | Section |
|---|---|---|
| Switch | *Grid charging switch* | Battery control |
| Power (W) | *Battery AC charging power* | Measurement & forecast → “Advanced” |
| Energy (kWh) | *Grid charged energy* | Measurement & forecast → “Advanced” |

The power makes sure that grid charging is not learned as household consumption, and helps to estimate the state of
charge. With the energy counter the integration splits the savings exactly into “cheap charging” and “PV”.

> **Tip:** If the plug has no energy counter, create one from its power with the helper *Integral* (Riemann sum).

The energy counters *Battery charged / discharged energy*, on the other hand, come from the battery itself: they count
everything that goes in and out – PV included.

### Mode selection

Many batteries and inverters have an operating mode, e.g. “self use”, “force charge” or “backup”. If you enter this
selection in the section *Battery control*, the next step asks which option belongs to which action:

| Action of the integration | Typical option |
|---|---|
| Charge from grid | force charge, grid charge, “Prioritize storage” |
| Hold | standby, backup, storage – or self use if a discharge power is controlled |
| Discharge | self use, “Prioritize supply” |
| Feed in PV | same as discharge (or leave empty) |

The integration then switches the mode to match the planned action. For *Hold*, do not use an option that forces
charging from the grid. If there is no suitable one, leave the field empty: after charging, the planner then switches
back to the option for *Discharge*.

## Change it later

The easiest way is the sidebar: **Battery planner → Settings** shows all fields on one page, grouped by topic; each
section is saved on its own. Alternatively *Settings → Devices & services → Smart Battery Planner → Configure* opens a
menu with all sections. Choose a section, adjust it, then choose **Save** in the menu. **Installation & assistant**
asks the questions about your installation again and detects the entities anew. Fields you rarely need are in the
collapsed section **“Advanced”**, the settings for the grid signal are under *Strategy* in **“Options for grid friendly
charging”**.

## All fields

| Section | visible | under “Advanced” |
|---|---|---|
| **Battery** | State of charge sensor, usable capacity, max. charging and discharging power | min./max. state of charge, efficiency, use measured efficiency, second state of charge sensor, estimate state of charge during outages |
| **Electricity price** | Price source: Tibber, Nord Pool or sensor with price forecast attributes | additional costs and VAT (for pure day-ahead prices), feed-in compensation |
| **Battery control** | Switch and power for grid charging, discharge power, mode selection | discharge switch, fixed power or zero export, minimum time between changes |
| **Measurement & forecast** | Grid power, inverter output, PV production, energy counters charged/discharged, PV forecast (one or more), presence | grid export power, AC charging power, battery power (hybrid inverter), grid charged energy, PV forecast factor, adjust PV forecast automatically, PV hint from a daily difference of, fallback base load, learning period, share of household consumption, states of a long absence, minimum duration of the absence, return |
| **Strategy** | Always charge below, charge fully at negative prices, grid friendly PV charging | Minimum price advantage; section “Options for grid friendly charging”: grid signal, signal sensor, reserve |

## Presence and vacation

While you are on vacation the house only needs the base load (fridge, router, standby). So that the battery does not
charge from the grid for the usual consumption, the integration can take a **long absence** into account: it then plans
with the *Fallback base load* instead of the learned consumption and leaves this time out when learning – after the
vacation the forecast is right again immediately. **Short absences** (shopping, work) change nothing: the washing
machine often runs during that time.

Set it up under *Configure → Measurement & forecast* (or in the sidebar under *Settings → Meter & consumption*):

| Field | What to enter |
|---|---|
| **Presence** | An entity that shows the absence – see below. |
| **States of a long absence** *(Advanced)* | For a helper with its own states: the state of the long absence, e.g. `long absence`. You can choose from the states of the helper as soon as *Presence* is saved. It then applies immediately. |
| **Minimum duration of the absence** *(Advanced)* | Without own states: how long nobody has to be home, default 24 h. |
| **Return** *(Advanced, optional)* | A date/time helper with the time of your return (see below). |

Suitable entities for **Presence**:

- **A helper “presence status”** (dropdown) with states such as *home*, *short absence*, *long absence* that your
  automations set – you then select `long absence` in the field *States of a long absence*.
- **A group of persons** or a single **person**: absent when nobody is home – together with the *minimum duration*.
- **The zone Home** (`zone.home`): absent when 0 persons are home.
- **A switch “vacation”** (`input_boolean`): absent while it is on.
- **A presence detector** (`binary_sensor` with device class *presence* or *occupancy*): absent when “off”.

During a long absence the *Diagnosis* shows until when the base load is used for planning; the tile *Action* and the
*Energy flow* card show “long absence”.

### Create a helper for your return

Without this helper the integration assumes that the absence lasts for the whole plan – until the presence changes.
With a helper it plans with the base load until your return and with the usual consumption after that. The battery is
then charged cheaply and in time before you are back.

1. *Settings → Devices & services → Helpers → Create helper → Date and/or time*.
2. Name e.g. **Return**, choose **Date and time**, *Create*.
3. In the integration, select the new helper `input_datetime.return` under *Return*.
4. Before the vacation, set date and time of your return – e.g. with a tile on the dashboard or by voice assistant.

A time in the past does not count, so you do not have to reset the helper after the vacation. A sensor with a
timestamp works as well, e.g. the end of a vacation event from your calendar.

## Removal

1. *Settings → Devices & services →* “Smart Battery Planner” → menu ⋮ of the entry → **Delete**. With several batteries,
   delete each entry. With the last one the page **Battery planner** disappears from the sidebar. Learned consumption,
   savings and efficiency are deleted as well.
2. Remove the cards of the integration from your dashboards and adjust automations that use its sensors.
3. In HACS (from Home Assistant 2026.11: *Settings → Marketplace*) “Smart Battery Planner” → menu ⋮ → **Remove**, then
   restart Home Assistant.

When it is deleted, the integration switches off charging from the grid. The output power of the inverter stays at the
last value – set it again in the manufacturer's app or in Home Assistant if necessary.

## Glossary

| Term | Meaning |
|---|---|
| **State of charge (SoC)** | How full the battery is, in percent. |
| **Usable capacity** | Energy you can actually take out of the battery, in kWh. |
| **Grid charging** | Charging the battery with power from the grid (instead of PV). |
| **Efficiency** | Share of the charged energy that comes out again when discharging (e.g. 85 %). The rest is lost while charging, storing and converting. |
| **Zero export** | The battery supplies exactly as much as the house needs right now – measured at the grid meter. |
| **Dynamic tariff** | Electricity tariff whose price changes every hour or quarter of an hour (e.g. Tibber). |
| **Instance** | One configured copy of the integration – one per battery system. |
| **Break-even charging price** | Up to this price it currently pays off to charge another kWh. |
