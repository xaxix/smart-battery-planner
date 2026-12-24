# Smart Battery Planner

**English** · [Deutsch](README.de.md)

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

Smart Battery Planner is an integration for Home Assistant. It looks at the electricity prices of the
coming hours, the solar forecast and your usual consumption, and works out when charging, holding and
discharging pays off most. If you like, it controls the battery itself. And it shows you **how much money
the battery saves**.

It fits any battery that Home Assistant can display – from a balcony solar battery to a hybrid inverter.
Brands are mentioned as examples only.

![Battery planner page in the sidebar: tiles with action, state of charge, electricity price, savings and efficiency, below them the chart with prices, planned charging and discharging, PV forecast and state of charge](assets/panel-preview-en.png)

## What it does

- **Plans up to 48 hours ahead** – as far as electricity prices are known. It charges from the grid only if
  that pays off after storage losses.
- **Takes sun and consumption into account.** It learns the consumption from the data of your grid meter and
  matches the PV forecast with the measured production.
- **Controls the battery itself** – or gives recommendations for your own automations.
- **Shows what you gain:** savings in money, the measured efficiency and a
  [balance](docs/en/sidebar.md#balance) with and without the battery.
- **Explains itself:** the [diagnosis](docs/en/sidebar.md#diagnosis) tells you why the battery charges tonight
  or why not, and checks the setup.
- **Starts washing machine, dryer and dishwasher at the cheapest time** (optional) –
  see [household appliances](docs/en/appliances.md).
- **Forecasts heat pump and wallbox separately** (optional) – see
  [large consumers](docs/en/appliances.md#large-consumers).
- **Keeps planning when the battery loses its connection** – important for devices connected through a cloud,
  see [cloud batteries](docs/en/devices.md#cloud-batteries).

Four dashboard cards are included:

| [Energy flow](docs/en/cards.md#energy-flow-card) | [Cheapest times](docs/en/cards.md#cheapest-times-card) |
|:---:|:---:|
| ![Energy flow card: the house with its consumption, surrounded by PV, grid and battery](assets/flow-card-preview-en.png) | ![Cheapest times card: price now, recommendation and the cheapest time windows](assets/price-card-preview-en.png) |
| What is happening, where does the power come from? | When is the best time for the laundry? |

The [Planned devices](docs/en/cards.md#planned-devices-card) card shows when your appliances run and the car charges.

![Battery plan card with prices, planned actions, PV and state of charge](assets/card-preview-en.png)

[Battery plan](docs/en/cards.md#battery-plan-card): prices, plan, PV and state of charge in one chart.

## What you need

The integration uses readings and switches that other integrations already provide in Home Assistant, e.g.
the one of your battery's manufacturer.

| | What | Example |
|---|---|---|
| **required** | State of charge of the battery in % | EcoFlow, SoC of the inverter |
| **required** | Electricity prices with a forecast | Tibber, Nord Pool, EPEX Spot, ENTSO-E |
| **required** | Capacity, charging and discharging power of the battery | 2 kWh, 800 W, 800 W |
| recommended | Grid power at the main meter, to learn the consumption | Shelly 3EM, Tibber Pulse, HomeWizard, IR reader |
| recommended | PV forecast if you have solar panels | Forecast.Solar, Solcast, Open-Meteo Solar Forecast |
| recommended | Energy counters of the battery, for savings and efficiency | charged and discharged energy in kWh |
| optional | Switch, power or operating mode of the battery, so that it can be controlled | grid charging switch, discharge power |
| optional | Household appliances, heat pump, wallbox | Miele, Home Connect, smart plug, evcc |

You also need Home Assistant with **HACS**, the community store for extensions – see [hacs.xyz](https://hacs.xyz).

> **Tip:** Set up the price source (e.g. Tibber) and the PV forecast in Home Assistant first. The assistant
> then finds both automatically.

## Installation and setup

1. **Download:** open HACS in Home Assistant (from Home Assistant 2026.11: *Settings → Marketplace*), search
   for “Smart Battery Planner” and download it.
2. **Restart Home Assistant** – also after every update.
3. **Add it:** *Settings → Devices & services → Add integration →* “Smart Battery Planner”.
4. **Answer the questions:** the assistant asks how your installation is built and then pre-fills the fields
   for battery, electricity price, control and measurement. You check them and add what is missing.
5. **Start with “Recommend only”:** set the *Mode* to it and watch the plan for a day. If everything looks
   right, switch to *Automatic*.

[Setup](docs/en/setup.md) shows in a diagram which device belongs in which field. Ready-made examples, e.g. for
EcoFlow and hybrid inverters, are in [recommended settings](docs/en/devices.md).

## The first days

- **Consumption:** if Home Assistant has been recording your grid meter for a while, the consumption forecast
  is available right away. From two weeks of data it distinguishes the days of the week. Without data the
  *Fallback base load* applies (default 300 W).
- **Prices:** the prices for tomorrow usually arrive in the early afternoon. The plan then covers the whole
  next day.
- **Savings:** they count as soon as energy comes out of the battery.
- **Efficiency:** the first measurement usually takes one or two full cycles. Until then the entered value
  applies (default 85 %).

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
| [Strategy](docs/en/strategy.md) | Additional charging rules, grid friendly PV charging |
| [Household appliances and large consumers](docs/en/appliances.md) | Start appliances cheaply, heat pump, wallbox, evcc |
| [Several batteries](docs/en/multiple-batteries.md) | Several systems on one meter |
| [Modes, entities and automations](docs/en/entities.md) | Modes, actions, sensors, ready-made automations |
| [How it is calculated](docs/en/calculation.md) | Planning, savings, learning, safety |

## Help and discussion

- [Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372) – questions, experiences and wishes. The
  [diagnostics file](docs/en/sidebar.md#diagnosis) helps with troubleshooting.
- [FAQ](FAQ.md) – frequent questions and what helps if something does not fit, in German
- [CHANGELOG](CHANGELOG.md) – changes per version, in German

## Development

### Quality scale

Home Assistant rates integrations with the
[Integration Quality Scale](https://contributors.home-assistant.io/core/quality-scale/). Only integrations that
belong to Home Assistant itself are graded there. The badge above is therefore **not an official seal**; it
says that the integration meets the rules up to Platinum. The status of each rule is listed in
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
