# Smart Battery Planner

**English** · [Deutsch](README.de.md)

[Setup](docs/en/setup.md) · [Recommended settings](docs/en/devices.md) · [Sidebar](docs/en/sidebar.md) ·
[Cards](docs/en/cards.md) · [Strategy](docs/en/strategy.md) ·
[Household appliances and large consumers](docs/en/appliances.md) ·
[Several batteries](docs/en/multiple-batteries.md) · [Modes, entities and automations](docs/en/entities.md) ·
[How it is calculated](docs/en/calculation.md) · [Roadmap](docs/en/roadmap.md) ·
[Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372) ·
[Diagnostics file](docs/en/sidebar.md#diagnosis) · [FAQ](FAQ.md) · [CHANGELOG](CHANGELOG.md)

[![hassfest](https://github.com/xaxix/smart-battery-planner/actions/workflows/hassfest.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/hassfest.yml)
[![HACS](https://github.com/xaxix/smart-battery-planner/actions/workflows/hacs.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/hacs.yml)
[![Tests](https://github.com/xaxix/smart-battery-planner/actions/workflows/tests.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/tests.yml)
[![CodeFactor](https://www.codefactor.io/repository/github/xaxix/smart-battery-planner/badge)](https://www.codefactor.io/repository/github/xaxix/smart-battery-planner)
[![Quality Scale: Platinum rules met](https://img.shields.io/badge/Quality%20Scale-Platinum%20rules%20met-8e9aaf)](#quality-scale)
[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz)
[![Release](https://img.shields.io/github/v/release/xaxix/smart-battery-planner)](https://github.com/xaxix/smart-battery-planner/releases)
[![Downloads latest release](https://img.shields.io/github/downloads/xaxix/smart-battery-planner/latest/total?label=Downloads%20latest%20release)](https://github.com/xaxix/smart-battery-planner/releases/latest)
[![Community Forum](https://img.shields.io/badge/Home%20Assistant-Community%20Forum-41BDF5?logo=home-assistant&logoColor=white)](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)

**Your home battery charges when electricity is cheap and powers the house when it is expensive.**

Smart Battery Planner is an extension (“integration”) for Home Assistant. It knows the electricity prices of
the coming hours, the forecast for your solar power and your usual consumption. From these it plans what the
battery should do in every quarter of an hour:

- **Charge:** electricity is cheap right now, the battery charges from the grid.
- **Hold:** the battery supplies nothing and saves its energy for more expensive hours. Solar power keeps charging
  it.
- **Discharge:** electricity is expensive, the battery powers the house.

If you like, it controls the battery itself; otherwise it just shows you what pays off. And it tells you
**how much money the battery saves**.

**Is it for me?** Yes, if you have a battery whose state of charge appears in Home Assistant and an electricity
tariff whose price changes during the day (e.g. Tibber). The planner helps most if the battery can also
charge from the grid. The data sheet or the manufacturer's app tells you whether it can. If it only charges from solar
power, the planner decides when it is best to use it. Brands are mentioned as examples only.

![Battery planner page in the sidebar: tiles with action, state of charge, electricity price, savings and efficiency, below them the chart with prices, planned charging and discharging, PV forecast and state of charge](assets/panel-preview-en.png)

## What it does

- **Plans up to 48 hours ahead** – as far as electricity prices are known. Storing electricity always loses some
  of it. The battery only charges from the grid if you save money in spite of these losses.
- **Takes sun and consumption into account.** It learns your usual consumption from the data of your grid meter. If
  you have solar panels (photovoltaics, PV for short), it also learns whether the forecast tends to be too high or too
  low for your home.
- **Controls the battery itself** – if Home Assistant can switch it. Otherwise it gives recommendations that you
  follow by hand or with your own automations.
- **Shows what you gain:** the savings in money, how much of the charged electricity comes out again (efficiency) and a
  [balance](docs/en/sidebar.md#balance) with and without the battery.
- **Explains itself:** the [diagnosis](docs/en/sidebar.md#diagnosis) tells you why the battery charges tonight
  or why not, and checks the setup.
- **Starts your washing machine, dryer and dishwasher at the cheapest time** (optional) –
  see [household appliances](docs/en/appliances.md).
- **Includes your heat pump and EV charger (wallbox) in the plan** (optional) – see [large
  consumers](docs/en/appliances.md#large-consumers).
- **Works with several PV systems and inverters** (optional) – for example solar panels on the roof and the garage.
  Each PV system gets its own forecast, see [setup](docs/en/setup.md#change-it-later).
- **Keeps planning when the battery loses its connection** – important for devices that only talk to Home
  Assistant through the internet, see [cloud batteries](docs/en/devices.md#cloud-batteries).

Four dashboard cards are included:

| [Energy flow](docs/en/cards.md#energy-flow-card) | [Cheapest times](docs/en/cards.md#cheapest-times-card) |
|:---:|:---:|
| ![Energy flow card: the house with its consumption, surrounded by PV, grid and battery](assets/flow-card-preview-en.png) | ![Cheapest times card: price now, recommendation and the cheapest time windows](assets/price-card-preview-en.png) |
| What is happening, where does the power come from? | When is the best time for the laundry? |

![Planned devices card: the dryer is running and 64 % done, the dishwasher starts tomorrow, the car charges for a good hour more](assets/devices-card-preview-en.png)

[Planned devices](docs/en/cards.md#planned-devices-card): what is running, for how much longer, and what starts when?

- **Time left at a glance:** for running appliances you see progress, time left and end. While the car is charging at
  the wallbox (charging station), you see how long it still takes and how much energy is missing.
- **Scheduled starts:** the planner finds the cheapest time. The card shows it with energy and approximate cost.
- **Bars:** green shows how far a device is. Blue shows when it runs or charges, matching the times at the top.
- **Only there when you need it:** with a switch in the settings of the card it disappears from the dashboard while nothing
  is running or scheduled.

Which devices are suitable and how to add them is explained under [household appliances](docs/en/appliances.md).

![Battery plan card with prices, planned actions, PV and state of charge](assets/card-preview-en.png)

[Battery plan](docs/en/cards.md#battery-plan-card): prices, plan, PV and state of charge in one chart.

## What you need

Smart Battery Planner, called “the planner” here, does not measure anything itself. It uses readings and switches that
already exist in Home Assistant, for example from the integration of your battery's manufacturer. Look under *Settings
→ Devices & services* to see whether yours is there.

| | What | Example |
|---|---|---|
| **required** | State of charge of the battery in % (often called “SoC”) | from the integration of the battery or the inverter |
| **required** | Electricity prices, including the coming hours | Tibber; for other tariffs an integration for day-ahead prices, e.g. Nord Pool or EPEX Spot |
| **required** | Size of the battery and how fast it charges and discharges; see the data sheet, you enter it by hand | 2 kWh, 800 W, 800 W |
| recommended | A meter at the main connection, to learn your consumption | Shelly 3EM, Tibber Pulse, HomeWizard, IR reader |
| recommended | with solar panels: a forecast for your solar power (PV forecast) | Forecast.Solar, Solcast, Open-Meteo Solar Forecast |
| recommended | Counters of the battery, for the savings | total charged and discharged energy in kWh |
| for control | something Home Assistant can switch the battery with; without it you get recommendations | smart plug in front of the charging cable, adjustable power, operating mode |
| optional | Household appliances, heat pump, wallbox | Miele, Home Connect (Bosch, Siemens), smart plug |

You also need Home Assistant with **HACS**, the community store for extensions – see [hacs.xyz](https://hacs.xyz).

> **Tip:** Set up the electricity prices (e.g. Tibber) and the solar forecast in Home Assistant first. The setup
> then finds both by itself.

## Installation and setup

1. **Download:** open HACS in Home Assistant (from Home Assistant 2026.11: *Settings → Marketplace*), search
   for “Smart Battery Planner” and download it.
2. **Restart Home Assistant** – also after every update.
3. **Add it:** *Settings → Devices & services → Add integration →* “Smart Battery Planner”.
4. **Answer the questions:** first you choose how your battery is connected. The fields for battery, electricity
   price, control and measurement are then filled in as far as possible. You check them and add what is missing.
   To be on the safe side, leave the fields for control (*Grid charging switch*, *Discharge power*, *Mode
   selection*) empty for now and add them later.
5. **Just watch at first:** open **Battery planner** in the sidebar on the left and set the *Mode* tile to
   **Recommend only**. Otherwise the planner controls the battery right away if you entered a control during the
   setup. Watch the plan for a day. If everything looks right, switch to **Automatic**.

**Did it work?** Then the page *Battery planner* shows the state of charge, the electricity price and a chart with
the plan. If something is missing, the *Diagnosis* tab tells you why.

[Setup](docs/en/setup.md) shows in a diagram which device belongs in which field. Ready-made examples, e.g. for
EcoFlow and hybrid inverters, are in [recommended settings](docs/en/devices.md).

## The first days

- **Consumption:** if Home Assistant has been recording your grid meter for a while, the consumption forecast
  is available right away. From two weeks of data it distinguishes the days of the week. Without data it uses the
  *Base load*: the power your house always needs, e.g. for fridge and router. The default is 300 W.
  You can change it under *Battery planner → Settings → Household consumption*.
- **Prices:** the prices for tomorrow usually arrive in the early afternoon. The plan then covers the whole
  next day.
- **Savings:** they count as soon as the battery powers the house. This needs the two counters of the battery (charged
  and discharged energy).
- **Efficiency:** it tells how much of the charged electricity comes out again. The default is 85 %. The first
  measurement is usually ready after the battery has been full and empty again once or twice, later if there is
  a lot of sun. The planner uses it from the third measurement on.

> **Tip:** If the battery charges differently than you expect, *Battery planner → Diagnosis* tells you why.

## How it fits together

![Overview: electricity prices, PV forecast, grid meter, battery, inverter and household appliances feed the planner; the results are automatic control, cheaply started appliances, savings, efficiency, a sidebar page with cards and sensors](assets/overview-en.svg)

<a id="haushaltsgeräte"></a>
<a id="dokumentation"></a>

## Documentation

| Page | Content |
|---|---|
| [Setup](docs/en/setup.md) | All steps and fields, diagram, presence and vacation, removal, glossary |
| [Recommended settings](docs/en/devices.md) | Examples per device, cloud batteries |
| [Sidebar](docs/en/sidebar.md) | Overview, history & plan, balance, appliances, settings, diagnosis |
| [Cards](docs/en/cards.md) | Battery plan, cheapest times, planned devices, energy flow, e-ink displays |
| [Strategy](docs/en/strategy.md) | Additional charging rules, storing solar power in a grid-friendly way |
| [Household appliances and large consumers](docs/en/appliances.md) | Start appliances cheaply, heat pump, wallbox |
| [Several batteries](docs/en/multiple-batteries.md) | Several batteries on one grid meter |
| [Modes, entities and automations](docs/en/entities.md) | What each mode and sensor means, ready-made automations |
| [How it is calculated](docs/en/calculation.md) | For the curious: planning, savings, learning, safety |
| [Your own designs](docs/en/designs.md) | Design the energy flow card yourself, no programming |
| [Translating](docs/en/translating.md) | Translate the interface into your language, no programming |
| [Roadmap](docs/en/roadmap.md) | What comes next |

## Help and discussion

- [Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372) – questions, experiences and wishes. If you
  need help, paste the [short report](docs/en/sidebar.md#short-report-for-the-forum) into your post.
- [FAQ](FAQ.md) – frequent questions and what helps if something does not fit, in German
- [CHANGELOG](CHANGELOG.md) – changes per version, in German

## Development

### Quality scale

Home Assistant rates integrations with the [Integration Quality
Scale](https://contributors.home-assistant.io/core/quality-scale/). Only integrations that belong to Home Assistant
itself are graded there. The badge above is therefore **not an official seal**; it says that the integration meets the
rules up to Platinum. The status of each rule is listed in
[`quality_scale.yaml`](https://github.com/xaxix/smart-battery-planner/blob/main/custom_components/smart_battery_planner/quality_scale.yaml).
Tests, strict type checking, hassfest and HACS run on every change.

### Contributing

Add settings for your device to [recommended settings](docs/en/devices.md#add-your-device); blueprints for
household appliances are described in [this guide](blueprints/README.md). To run the tests:

```bash
pip install -r requirements_test.txt
pytest
```

License: [MIT](LICENSE)
