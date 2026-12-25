# Household appliances and large consumers

**English** · [Deutsch](../de/appliances.md) · [Back to the start page](../../README.md)

**Contents:** [Add an appliance](#add-an-appliance) · [Let the appliance start](#let-the-appliance-start) ·
[Washing and drying](#plan-washing-and-drying-together) · [Your own automations](#your-own-automations) ·
[Large consumers](#large-consumers) · [evcc](#evcc)

## Household appliances

For washing machine, dryer or dishwasher the integration finds the **cheapest start time** and counts the run in the
battery plan. Electricity prices, PV forecast and battery are calculated together – a run with sun or with a cheaply
charged battery can cost less than the one at the lowest electricity price. An automation in Home Assistant starts the
appliance. There are ready-made templates for that, called *blueprints*.

This is how it works:

1. [Add an appliance](#add-an-appliance) – the planner learns its energy and duration.
2. [Let the appliance start](#let-the-appliance-start) – with the matching template. Without this step the planner only
   shows you what your appliance consumes.

### Add an appliance

*Settings → Devices & services → Smart Battery Planner → Add appliance* and select the device. For Miele and Home Connect
the integration recognizes the matching sensors itself, for others you select them.

| Field | Meaning |
|---|---|
| **Energy per run** / **Duration per run** | Apply until the first measured run. If the appliance does not report its energy consumption, the energy applies permanently. |
| **Status** | Sensor that shows whether the appliance is running. An appliance without Wi-Fi has none: leave the field empty, the energy and duration you enter then apply. Otherwise it tells the integration when a run starts and ends. |
| **Program** | Energy and duration are learned per program, from the last five runs. Single unusual runs hardly count. |
| **Energy consumption** | Counter of the appliance or its smart plug (kWh or Wh). |
| **Remaining time or end** | The duration is then known even before the first run. |
| **Runs next** | Optional: the appliance that usually runs right after it, e.g. the dryer after the washing machine. Appears as soon as a second appliance has been added. |

Each appliance gets two sensors: **Planned start** and **Energy per run** (with the learned values per program).

> **Tip:** The integration learns energy and duration with every run. For Miele the sensor *Energy consumption* is
> disabled at first – enable it on the device **before** you add the appliance. If your appliance does not report its
> consumption (e.g. through Home Connect), select the counter of its smart plug under *Energy consumption*.

### Delayed start at the appliance

If you set the start of a Miele or Home Connect appliance on the appliance itself or in its app, the integration
recognizes it and counts the run in the battery plan. Miele calls this *SmartStart*. The time you set there is the
latest possible start; if an automation finds an earlier, cheaper time, the appliance starts then.

### Let the appliance start

A *blueprint* is a ready-made template for an automation, you only fill in a few fields:

1. In the table below, click *Import blueprint* for your appliance and confirm the import.
2. Under *Settings → Automations & scenes → Blueprints*, click *Create automation* at “Smart Battery Planner”.
3. Fill in the fields (see below) and save. All fields carry their name in German and English.

**How do I know it works?** As soon as the appliance is scheduled, *Battery planner → Appliances* shows its planned start.
You find the same templates there, too.

| Appliance | Blueprint |
|---|---|
| **Miele** (SmartStart or delayed start) | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fmiele.yaml) |
| **Bosch, Siemens, Neff, Gaggenau** (Home Connect) | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fhome_connect.yaml) |
| **All others** – you define how your appliance starts | [![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fany_appliance.yaml) |

**Miele:** select *Status*, *Start* (the start time) and the *Start button* of your appliance. The Miele integration
creates all three. After that, set SmartStart with the latest start on the appliance as usual and allow remote start.
As soon as the appliance waits for its start, the automation looks for the cheapest time in this window. It
recalculates every 30 minutes in case prices or sun change, and right away when you change the window on the
appliance. If the connection fails, the appliance starts by itself at the time you set.

**Home Connect:** select *Operation state* and when the appliance has to be *Finished by*. Then there are two ways, on
their own or combined:

- **With the push of a button:** choose e.g. a button as *Trigger*. Your *Standard program* is scheduled (preset: Eco
  50 °C); you do not have to select anything on the appliance.
- **Directly on the appliance:** enable *Plan when switched on* and select *Selected program* and *Power switch*. Switch
  the appliance on, select a program and leave it: after 5 minutes it is scheduled.

If a program should run immediately, start it on the appliance as usual. The appliance receives the delayed start right
away and starts by itself, even if Home Assistant is not running then. Remote start has to be allowed on the appliance.

**Other appliances:** under *How my appliance starts* choose what Home Assistant should switch for that, for example a
button or a switch. A smart plug is only enough if your appliance continues by itself after being switched on. Try it:
start a program, switch the plug off and on again. If you select the *Status*, the automation repeats the start if
nothing happens.

Under *On problems* you can have a message sent to you. Enter `{{ problem }}` as its text, the message then says what
went wrong. Switch off automations that have started your appliances so far – otherwise both will start them.

> **Tip:** Blueprints are updated separately from the integration. To get the latest version, import the blueprint again
> in the blueprint overview of Home Assistant. Your automations and inputs are kept.

### Plan washing and drying together

Select *Runs next* in the sidebar under **Battery planner → Appliances** or with *Change appliance*. The integration then
looks for the start time at which both runs together are cheapest. The latest start still applies to the first appliance.
You start the second one yourself as usual. Until then the battery counts its run as “expected”; if it does not start
within two hours, it is dropped.

### Your own automations

*For advanced users.* The action `smart_battery_planner.best_start` returns the best start time as a response:

| Parameter | Meaning |
|---|---|
| `appliance` | The appliance you added. Without it, give `duration` and `energy`. |
| `latest_start` / `latest_end` | Latest start or finished by. Without a limit the next 24 hours apply. |
| `reserve` | `true`: the run is counted in the battery plan. If the appliance does not start within 30 minutes after the planned time, it is dropped. |
| `program`, `duration`, `energy` | Describe the run (min, kWh). Default: selected program, learned values. |
| `config_entry_id` | Only needed without an appliance and with several instances. |

The response contains `start`, `end`, `delay_seconds` (seconds until the start), `cost` and `cost_now` (cost of the run at
the best time or right now), `savings`, `energy_kwh`, `duration_minutes`, `energy_source` (`learned`, `learned_other`,
`configured` or `given`), `deadline_met` and `prices_until`. If *Runs next* is set for the appliance, the costs apply to
both runs, and `follow_up` gives `name`, `start`, `end` and `energy_kwh` of the second one. The search covers the time
for which electricity prices are known.

### More manufacturers

*For developers.* One line in
[`appliance_profiles.py`](../../custom_components/smart_battery_planner/appliance_profiles.py) is enough for the
sensors of further appliances to be recognized. How to contribute a blueprint is described
[here](../../blueprints/README.md).

## Large consumers

The integration forecasts heat pump, wallbox and other large consumers separately from the rest of the household. The
battery then lasts for the expensive hours on cold days too, and a charging car does not upset the learned household
consumption. These consumers are not controlled.

**Add one:** *Settings → Devices & services → Smart Battery Planner → Add large consumer*, select the *Kind* and, if
possible, the *Device*. Matching sensors are pre-filled.

| Kind | How it is forecast | Fields |
|---|---|---|
| **Heat pump** | consumption per day from the outdoor temperature, spread over the usual hours | *Power*, *Weather service*, optionally *Outdoor temperature* (own outdoor sensor) |
| **Wallbox** | only while the car charges or charging is planned | *Power*, *Do not discharge the battery into the car*, optionally *Planned start of charging*, *Planned end of charging*, *Remaining energy* |
| **Other consumer** | at its usual times of the day | *Power* |

The meter you entered in the planner has to measure the consumer as well. If your heat pump is billed through a
separate meter of the electricity supplier, do not add it. A smart plug or power sensor at the device, on the other
hand, is needed for the field *Power*. After about a week of readings it is forecast separately, before that it
belongs to the learned household consumption. The heat pump also needs at least 7 days with different temperatures.
With an outdoor sensor of your own the integration also uses the stored values of the past months.

**Battery and car:** with *Do not discharge the battery into the car* (default: on) the battery only supplies the rest of
the house while the car charges. If its discharge power cannot be set, it supplies nothing at all during that time.

### evcc

*Only relevant if you have an electric car.* [evcc](https://evcc.io) is a separate program that charges electric cars cheaply
and with solar power. We recommend it for charging the car. The roles are clear: **evcc controls the car, the battery
planner the home battery.**

1. Set up evcc and install the integration *evcc* ([ha-evcc](https://github.com/marq24/ha-evcc)) in HACS.
2. In Home Assistant, enable the sensors **Plan: Start (projected)** and **Plan: End (projected)** of the loadpoint
   (evcc's name for the wallbox). They are disabled at first: click the sensor → gear → *Enabled*.
3. In the battery planner choose *Add large consumer → Wallbox* and your loadpoint from evcc as *Device*. Power, planned
   start and end of charging and remaining energy are then filled in.
4. Switch off the control of the home battery in evcc (discharge lock, grid charging, optimizer). Otherwise both work
   against each other. The diagnosis tells you if it is still on.

When you create a charging plan in evcc, the battery planner takes the charging into account. You enter the target state
of charge and the size of the car battery in evcc only: they are already part of the start and end of the plan. The
energy follows from them with the highest charging power measured.

If you have already added the wallbox, add the two sensors with *Change large consumer* under *Planned start of
charging* and *Planned end of charging*.
