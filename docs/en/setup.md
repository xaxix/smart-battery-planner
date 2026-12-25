# Setup

**English** · [Deutsch](../de/setup.md) · [Back to the start page](../../README.md)

When you add the integration, an assistant leads you through five steps. Terms you do not know are [explained
below](#glossary). Installation and the short version are on the [start page](../../README.md#installation-and-setup).

**Contents:** [The steps](#the-steps) · [What goes where?](#what-goes-where) ·
[Notes on individual fields](#notes-on-individual-fields) · [Change it later](#change-it-later) ·
[All fields](#all-fields) · [Presence and vacation](#presence-and-vacation) · [Removal](#removal) ·
[Glossary](#glossary)

## The steps

### Your installation

First the assistant asks how your installation is built:

| Question | Used for |
|---|---|
| **How is the battery connected?** | suitable defaults; the next table shows which answer fits you |
| **Integration of the battery / the inverter / the grid meter** – choose from the integrations of your Home Assistant | suggestions come from these devices only |
| **Smart plug in front of the battery** – the plug the battery's charging cable is connected to | switches charging and measures how much is charged from the grid |
| **Smart plug at the inverter** – the plug through which the power gets into the house | measures how much power solar panels and battery supply to the house |

**Which answer fits?** An *inverter* is the device that converts the power from solar panels or battery for the sockets in
your house.

| Answer | Fits if … | Example |
|---|---|---|
| *Power station or battery with a micro inverter (balcony solar)* | battery and inverter are two devices, both connected to normal sockets | EcoFlow Delta with PowerStream |
| *Hybrid inverter with battery* | solar panels and battery are connected to the same, permanently installed inverter | Sungrow, Huawei, Fronius |
| *Battery with its own inverter on the house grid* | the battery charges and supplies through a single cable, even if solar panels are plugged directly into it | balcony battery with just one plug |
| *Recommendations only, no control* | the planner should not switch anything | |
| *Other / not sure* | you are not sure; you then fill in the fields yourself | |

**Only one plug?** If your battery charges and supplies through the same cable, leave both questions about the smart
plugs empty. If the plug were used as the charging switch, a switched-off battery could no longer supply the house
either. Use the readings and switches of the battery itself instead.

All questions are optional. The integration then looks for matching *entities* – that is what Home Assistant calls
single readings and switches – and pre-fills the fields. You check the suggestions and add what is missing. Every
field shows the expected unit and an example. Settings you rarely need are in the collapsed section **“Advanced”** and
start with sensible values.

### Battery

State of charge sensor, usable capacity, maximum charging and discharging power. The *usable* capacity is the energy
you can really take out. If the data sheet gives only one number, use that. Under “Advanced”: minimum state of charge
(default 10 %; the battery always keeps this rest, you do not have to deduct it from the capacity) and maximum state
of charge, efficiency, and a second state of charge sensor for devices that lose their connection.

### Electricity price

If you are a **Tibber** customer, choose Tibber. Nothing else is needed, because Tibber delivers final prices.

For **other dynamic tariffs** use the day-ahead prices. Set up the integration Nord Pool or EPEX Spot first. For Nord
Pool choose *Nord Pool*, for EPEX Spot and all others *Sensor with price forecast attributes* and then the price
sensor. It has to know the prices of the coming hours: you see the price list when you search for the sensor under
*Developer tools → States*. Then enter under “Advanced” what your supplier adds to the day-ahead price (grid fees,
levies), **without VAT**, and below it the VAT rate. Both are in your contract or on your bill; in Germany they are
usually 15 to 20 ct/kWh and 19 %.

### Battery control

Leave it empty if the integration should only plan and recommend, or if you want to watch first. You can add it at any
time. If it should control the battery itself, enter what your battery offers. You do not need everything:

- *Grid charging switch* or *Grid charging power* – so that the battery charges from the grid. One of them is enough.
- *Discharge power* – how much power the battery supplies to the house. In this case switch off the manufacturer's own
  control in its app (zero export, link to a meter), otherwise the two work against each other.
- *Discharge power mode* (under “Advanced”) – if you have a meter at the main connection, choose *Follow grid meter (zero
  export)*: the battery then only supplies as much as the house needs right now. Without a meter leave it at *Fixed power*,
  the default is 200 W.
- *Mode selection* – the operating mode of your battery, e.g. “self use” or “force charge”. This is not the *Mode* of the
  planner (“Automatic”, “Recommend only”). You then assign the matching option to each action.

[Recommended settings](devices.md) shows which entities fit for common devices.

### Measurement & forecast

- *Grid power* – what flows at the main meter right now: plus means you import power, minus means you export it.
- *Inverter output power* – what the inverter supplies to the house right now. With a hybrid inverter only the solar power,
  see [hybrid inverter](devices.md#hybrid-inverter-with-battery).
- *Battery AC charging power* (under “Advanced”) – how many watts the battery charges with from the socket right now. The
  [balance](sidebar.md#balance) is built from this value and the inverter output power.
- *PV production* – what your solar panels produce right now. If every panel has a sensor of its own, select all of them;
  they are added up.
- *Battery charged / discharged energy* – the counters of the battery, needed for the savings.
- *PV forecast* – the forecast for your solar power.

### Done – what now?

The sidebar on the left now shows **Battery planner**. If you see state of charge, price and a plan there, everything
worked. If not, the *Diagnosis* tab tells you what is missing.

The mode is *Automatic* at first: if you entered a control, the planner switches the battery right away. If you want to
watch first, set the *Mode* tile to **Recommend only**.

The rules under [Strategy](strategy.md) start with default values and can be adjusted later.

## What goes where?

The diagram shows a common installation: battery and inverter are connected through smart plugs, a power meter
measures at the main connection. Each number stands for a device; next to it you see which values it provides and which
field they belong in. If you do not have all devices, simply enter what you have.

<p align="center"><img src="../../assets/setup-en.svg" alt="Typical installation: 1 main meter provides the grid power; 2 smart plug in front of the battery provides grid charging switch, AC charging power and energy charged from the grid; 3 smart plug at the inverter provides the inverter output power; 4 battery provides state of charge, energy counters and charging power; 5 inverter provides PV production, discharge power, mode selection and second state of charge; 6 electricity tariff provides the price source; 7 PV forecast" width="900"></p>

## Notes on individual fields

### Find the right entity

In Home Assistant an *entity* is a single reading or switch, e.g. `sensor.battery_level`. The part before the dot tells
what it is: `sensor` is a reading, `switch` a switch, `number` an adjustable number and `select` a list to choose from.

**Power or energy?** *Power* in watts (W) is what flows right now. *Energy* in kilowatt hours (kWh) is what has added up
over time – like speed and mileage in a car.

The assistant suggests matching entities – most accurately if you name the integrations and smart plugs in the first
step **Your installation**. To check: open *Settings → Devices & services → Entities* and search for the device. The
unit helps with the assignment:

| Field | Unit | How to recognize it |
|---|---|---|
| State of charge | % | value between 0 and 100, rises while charging |
| Grid power, inverter output power, PV production | W or kW | changes all the time |
| Energy counters charged / discharged | kWh or Wh | only rises, never gets smaller |
| Charging power, discharge power (control) | W | an adjustable number (`number`) |
| Grid charging switch | – | `switch` with on/off |
| Mode selection | – | `select` with several options |

### Capacity and power

- **Usable capacity:** the energy you can take out of the battery according to the data sheet (e.g. 2.0 kWh). If
  it gives only one number, use that. For several coupled batteries, the sum.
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

**Is the sign right?** Switch on the kettle: the value has to rise. If it drops, you need a sensor with the sign
reversed: *Settings → Devices & services → Helpers → Create helper → Template → Sensor*. Enter `{{
-(states('sensor.your_meter') | float) }}` with the name of your sensor as the template, W as the unit, *Power* as the
device class and *Measurement* as the state class.

The integration learns your consumption from this sensor. Home Assistant remembers the values of almost all meters by
itself, you do not have to do anything.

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

> **Tip:** If the plug only shows its power and no energy, leave the energy field empty. If you want it more precise,
> create the counter yourself: *Settings → Devices & services → Helpers → Create helper → Integral* and choose the power
> of the plug.

The energy counters *Battery charged / discharged energy*, on the other hand, come from the battery itself: they count
everything that goes in and out – PV included.

### Mode selection

Many batteries and inverters have an operating mode, e.g. “self use”, “force charge” or “backup”. If you enter this
selection in the section *Battery control*, the next step asks which option belongs to which action:

| Action of the integration | What should happen | Typical option |
|---|---|---|
| Charge from grid | The battery charges from the grid. | force charge, grid charge, “Prioritize power storage” |
| Hold | The battery supplies nothing and saves its energy for later. | standby, backup, storage. If a *Discharge power* is entered as well: the same option as for *Discharge* |
| Discharge | The battery supplies the house. | self use, “Prioritize power supply” |
| Feed in PV | Solar power goes to the grid first, see [storing solar power in a grid-friendly way](strategy.md#grid-friendly-pv-charging). | leave empty |

With a *Discharge power* the planner holds the battery by turning the power down. *Hold* then does not need an
operating mode of its own.

The integration then switches the mode to match the planned action. For *Hold*, do not use an option that forces
charging from the grid. If there is no suitable one, leave the field empty. Holding then only works if a *Discharge
power* or a *Discharge switch* is entered; otherwise the battery supplies the house in these hours as well.

## Change it later

The easiest way is the sidebar: **Battery planner → Settings** shows all fields on one page, grouped by topic; each
section is saved on its own. Alternatively *Settings → Devices & services → Smart Battery Planner → Configure* opens a
menu with all sections. Choose a section, adjust it, then choose **Save** in the menu. **Installation & assistant**
asks the questions about your installation again and detects the entities again. Fields you rarely need are in the
collapsed section **“Advanced”**, the settings for the grid signal are under *Strategy* in **“Options for grid friendly
charging”**.

## All fields

During the setup and under *Configure* the fields are sorted a little differently than in the sidebar. The last column tells
you where to find them under *Battery planner → Settings*.

| Section | visible | under “Advanced” | in the sidebar |
|---|---|---|---|
| **Battery** | Battery state of charge, usable capacity, max. charging and discharging power | minimum and maximum state of charge, efficiency, use measured efficiency, second state of charge sensor, estimate state of charge during outages | Battery; charging power under *Charging from the grid*, discharging power under *Discharging & inverter* |
| **Electricity price** | Price source: Tibber, Nord Pool or sensor with price forecast attributes | additional costs and VAT (for pure day-ahead prices), feed-in compensation | Electricity price |
| **Battery control** | Grid charging switch and power, discharge power, mode selection | discharge switch, discharge power mode, fixed discharge power, minimum time between changes, wake up battery after connection loss | Charging from the grid; Discharging & inverter; Operating mode of battery or inverter; waking up under *Battery* |
| **Measurement & forecast: consumption** | Grid power, presence | grid export power, fallback base load, learning period, share of household consumption, states of a long absence, minimum duration of the absence, return | Meter & consumption |
| **Measurement & forecast: battery** | Inverter output power, battery charged and discharged energy | battery AC charging power, grid charged energy, battery power (hybrid inverter), battery power is negative when discharging | Discharging & inverter; counters under *Battery*, values for charging under *Charging from the grid* |
| **Measurement & forecast: sun** | PV production, PV forecast | PV forecast factor, adjust PV forecast automatically, PV hint from a daily difference of (when Home Assistant reports a bad forecast) | PV & forecast |
| **Strategy** | Always charge below, charge fully at negative prices, fill up when cheap, consumption margin, grid friendly PV charging, regular full charge | Minimum price advantage; sections of their own for “Fill up when cheap” and grid friendly charging | Strategy |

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
| **States of a long absence** *(Advanced)* | For a helper with its own states: the state of the long absence, e.g. `long absence`. First select *Presence* and save, then choose the state here. As soon as the helper has it, you count as absent, without a minimum duration. |
| **Minimum duration of the absence** *(Advanced)* | Without own states: how long nobody has to be home, default 24 h. |
| **Return** *(Advanced, optional)* | A date/time helper with the time of your return (see below). |

Suitable entities for **Presence**:

- **A helper “presence status”** (dropdown) with states such as *home*, *short absence*, *long absence* that your
  automations set – you then select `long absence` in the field *States of a long absence*.
- **A group of persons** or a single **person**: absent when nobody is home – together with the *minimum duration*.
- **The zone Home** (`zone.home`): absent when 0 persons are home.
- **A switch “vacation”** (`input_boolean`): absent while it is on. The *minimum duration* counts here as well; if the switch
  should apply sooner, set it shorter.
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
| **PV** | Photovoltaics: power from solar panels. |
| **PV forecast** | Prediction of how much power your solar panels will produce in the coming hours. |
| **Inverter** | Device that converts the power from solar panels or battery for the sockets in your house. A *micro inverter* is a small one for a few panels; a *hybrid inverter* connects panels and battery together. |
| **State of charge (SoC)** | How full the battery is, in percent. |
| **Hold** | The battery supplies none of its stored energy and does not charge from the grid. If you still see it supplying power, that is solar power going straight to the house. Its energy is kept for more expensive hours, solar power keeps charging it. |
| **Entity** | A single reading or switch in Home Assistant. |
| **Attribute** | Additional information of a sensor. You see it under *Developer tools → States*. |
| **AC charging power** | Power the battery charges with from the socket (AC = alternating current, the kind that comes out of the socket). |
| **Base load** | Power the house always needs, e.g. for fridge and router. |
| **Minimum price advantage** | You have to save at least this much per kWh for charging to pay off. The amount stands for the wear of the battery. |
| **Blueprint** | Ready-made template for an automation. You only fill in a few fields. |
| **Usable capacity** | Energy you can actually take out of the battery, in kWh. |
| **Grid charging** | Charging the battery with power from the grid (instead of PV). |
| **Efficiency** | Share of the charged energy that comes out again when discharging (e.g. 85 %). The rest is lost while charging, storing and converting. |
| **Zero export** | The battery only supplies as much as the house needs right now, so that no battery power goes to the grid. This is measured at the grid meter. |
| **Dynamic tariff** | Electricity tariff whose price changes every hour or quarter of an hour (e.g. Tibber). |
| **Instance** | Smart Battery Planner added once. If you have several batteries, you add it once for each. |
| **Break-even charging price** | Up to this price it currently pays off to charge another kWh. |
