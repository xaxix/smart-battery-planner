# Dashboard cards

**English** · [Deutsch](../de/cards.md) · [Back to the start page](../../README.md)

A dashboard is a page in Home Assistant that you put together yourself. The cards for it are already installed with the
integration:

1. Open a dashboard, click the pencil at the top right (*Edit*) and then *Add card*.
2. Search for “Smart Battery Planner” and choose the card you want.
3. Select the **“Action”** sensor of the battery planner and save.

You can set everything with a click in the card's window. You only need the text blocks (YAML) on this page if you prefer
to edit cards as text. With several batteries, add one card per battery.

**Contents:** [Battery plan](#battery-plan-card) · [Cheapest times](#cheapest-times-card) · [Planned
devices](#planned-devices-card) · [Energy flow](#energy-flow-card) · [More elements](#more-dashboard-elements)

## Battery plan card

<p align="center"><img src="../../assets/card-preview-en.png" alt="Battery plan card" width="720"></p>

- **Electricity prices** as areas from today until the end of the known prices. Past prices are pale; in the future the
  color shows the **planned action**.
- **PV (solar power):** the forecast as an orange curve, what was really produced today as a green area.
- **State of charge:** today's history as a solid line, the plan dashed. The history shows the state of charge the
  integration plans with – even if the battery had no connection in between.
- **Key figures:** current action, next grid charging with target state of charge, average charge price.
- **Optional:** an axis of its own for the state of charge in % and the [cost of the stored
  energy](#cost-of-the-stored-energy) as a line.
- Tap or hover to see the details per quarter of an hour.

**Customize:** in the card editor choose under **“Display”** which elements appear and under **“Colors”** the color of
each element. Hidden actions appear as a normal price area. For **e-ink displays** there is *Black and white*: the
actions then appear as patterns (charging black, discharging hatched, feeding in dotted), the lines differ by their dash
pattern. The same options are available in YAML:

```yaml
type: custom:smart-battery-planner-card
entity: sensor.smart_battery_planner_action   # Action sensor of your instance
title: Balcony battery                        # optional
hours: 24                                     # optional: only the next x hours
show_history: true          # today's history (actual values)
show_load: false            # consumption forecast
show_charge: true           # action "Charge from grid"
show_discharge: true        # action "Discharge"
show_feed_in: true          # action "Feed in PV"
show_pv_forecast: true
show_pv_actual: true
show_soc: true              # state of charge (history and plan)
show_kpis: true             # key figures above the chart
show_soc_axis: false        # own axis for the state of charge (%)
show_stored_cost: false     # cost of the stored energy (ct/kWh, plan)
show_past_actions: false    # today's actions in the past area, hatched
monochrome: false           # black and white for e-ink displays (colors are ignored)
colors:                     # optional, each color on its own: "#rrggbb" or [r, g, b]
  price: "#90caf9"
  charge: "#1e88e5"
  discharge: "#fb8c00"
  feed_in: "#26a69a"
  past: "#b0bec5"
  pv_forecast: "#f57c00"
  pv_actual: "#43a047"
  soc: "#7e57c2"
  load: "#78909c"
  stored_cost: "#d81b60"
```

### What does the right axis show (kW)?

How much power the solar panels supply (**PV forecast** and **PV (actual)**) and how much the house needs
(**Consumption**). The purple line is the **state of charge** of the battery: empty at the very bottom, 100 % at the very
top. It can have an axis of its own.

### Cost of the stored energy

The line shows what a kWh costs that you take out of the battery. **If the electricity price is above the line,
discharging saves money. If it is below, it does not.**

- **Power from the grid** costs what you paid while charging. **Solar power** costs what you would have received for
  feeding it in (0 ct without compensation).
- Storage losses and the wear of the battery (*Minimum price advantage*) are added.

An example: you charge at 34.6 ct. Only 85 % comes out again, so a kWh taken out costs 34.6 ÷ 0.85 = 40.7 ct. With 1 ct of
wear it is 41.7 ct.

When the sun charges the battery, the line falls. When the battery is empty, it ends. The paler part is the day so far,
from now on it shows the plan.

## Cheapest times card

For the question “Should I do the laundry now or better wait?”: *Add card →* “Cheapest times (Smart Battery Planner)”
and select the **“Action”** sensor again.

<p align="center"><img src="../../assets/price-card-preview-en.png" alt="Cheapest times card: price now 25.2 ct (medium), recommendation to wait until 12:00 with solar power, colored price bar with the three best time windows, choice of 1 h, 2 h, 3 h and the list of the cheapest times" width="420"></p>

- **Price now**, rated *cheap*, *medium* or *expensive* compared with the next 24 hours.
- **Recommendation:** *Now is a good time* – or *Better wait* with start time, price and approximate savings.
- **Price bar** from now until the end of the known prices (green = cheap, red = expensive) with the best windows.
- **Choose a run time** (e.g. 1 h, 2 h, 3 h) – the card looks for windows that are cheap for the whole run, not just for
  a quarter of an hour. At almost the same price the earlier window comes first: nobody waits until tomorrow for 0.2 ct.
  The card remembers the last run time you chose. With *Preselected run time* it always starts with the same one.
- **☀ Solar power:** here the plan expects solar power to be left over that the battery cannot take – ideal for doing the
  laundry. It only costs you the feed-in compensation you miss. Solar power that would otherwise go into the battery counts
  at the normal price, because you will miss it later.
- **🔋** marks times when the battery itself charges from the grid – electricity is cheap then anyway.
- **Wall and e-ink displays:** *Black and white* works without colors and shades of gray. *Font size* and *Size of the
  current price* make the card readable from a distance. Without touch, hide the run time buttons and set the run time
  with *Preselected run time*. Timeline and symbol explanation can be hidden as well.

```yaml
type: custom:smart-battery-planner-price-card
entity: sensor.smart_battery_planner_action   # Action sensor of your instance
title: When to wash?        # optional
durations: 1, 2, 3          # run times to choose from in hours
default_hours: 2            # optional: preselected run time (otherwise the last one chosen)
power: 1                    # power of the appliance in kW (for solar power and savings)
count: 3                    # number of time windows (1-5)
monochrome: false           # black and white for e-ink displays
font_size: 100              # font size in % (e.g. 140 for e-ink displays)
price_size: 100             # size of the current price in %
hide_durations: false       # hide the run time buttons (displays without touch)
hide_timeline: false        # hide the timeline (price bar)
hide_legend: false          # hide the symbol explanation
```

## Planned devices card

When does the dishwasher start, and when does the car charge? *Add card →* “Planned devices (Smart Battery Planner)” and
select the **“Action”** sensor.

<p align="center"><img src="../../assets/devices-card-preview-en.png" alt="Planned devices card: the colored price bar at the top, below it one row per device with start, end, energy and cost; the dryer is running and shows its progress, the dishwasher is scheduled for tomorrow, the car is charging" width="420"></p>

- **One row per device** with start and end, program, energy and approximate cost at the electricity price of that time.
- **Device is running:** the green bar shows how far the program is, for example “running · 64 %”. It counts from the
  start to the expected end. The time left is shown next to it.
- **Car is charging:** the card shows the time left, the end and how much energy is missing. The blue bar shows when it
  charges, also with breaks in between.
- **Device is scheduled:** the blue bar shows when it runs. It sits exactly below the matching time in the bar
  *Electricity price*. In that bar green means cheap and red expensive. A hatched bar is not certain yet: the dryer,
  for example, usually runs after the washing machine, or the device starts at this time at the latest.
- **Choose and sort devices:** without a selection everything that is running or scheduled appears, sorted by time. If
  you tick devices in the card editor, only these are shown, also with “not scheduled”. Change the order there with the
  arrows.
- **Show it only when needed:** switch on *Hide the card when nothing is running or scheduled*. If you ticked devices,
  only these count: when all of them are “not scheduled”, the card disappears. It stays visible while you edit the
  dashboard.

```yaml
type: custom:smart-battery-planner-devices-card
entity: sensor.smart_battery_planner_action   # Action sensor of your instance
title: Planned devices      # optional
devices:                    # optional: only these devices (name), in this order
  - Dishwasher
monochrome: false           # black and white for e-ink displays
font_size: 100              # font size in % (e.g. 140 for e-ink displays)
hide_timeline: false        # hide the price bar and the bars
hide_empty: false           # hide the card when nothing is running or scheduled
```

## Energy flow card

Instead of separate displays for state of charge, grid power and price, this card shows at a glance what is happening:
*Add card →* “Energy flow (Smart Battery Planner)” and select the **“Action”** sensor.

<p align="center"><img src="../../assets/flow-card-preview-en.png" alt="Energy flow card: Holding the charge; in front of a bright sky the house with 180 W, PV supplies 390 W, of which 60 W go to the house and 330 W directly into the battery, the grid supplies 120 W to the house; below: house supplied by PV 33 % and grid 67 %, price now, state of charge, savings today, next step and cheapest time window for 2 hours" width="420"></p>

- **At the top** what the battery planner is doing – e.g. *Charging from the grid* or *Supplying the house* – and the
  mode if it is not *Automatic*.
- **In the middle** the house with its consumption, surrounded by PV, grid and battery with their power and state.
  Glowing dots move in the direction of the flow, the faster the more power flows – also directly, without a detour
  through the house: PV or grid charge the battery, PV or battery feed into the grid. The battery shows whether it is
  charging, supplying or *holding* (it gives off nothing and saves its energy for later).
- **House supplied by:** the ring around the house is colored by origin; below it you see which share of the consumption
  currently comes from PV, battery and grid.
- **Sky in the background:** bright during the day, dark with moon and stars at night; it can be hidden.
- **At the bottom** price now, state of charge, savings today, the next planned step and the **cheapest time window** for
  an appliance (run time adjustable, default 2 h).

### Choose a design

If you already have the card, open its editor: in the dashboard select the pencil at the top right, then *Edit* on the
card. Under **Design** you choose what it looks like. The values are the same in every design.

![The six designs of the energy flow card: house view as a house and as a flat in the rain, dark, standard, tablet, simple and list](../../assets/flow-designs-en.png)

The text below the pictures (origin of the electricity, price, next step) is left out here.

- **Standard:** as described above.
- **Tablet:** large numbers, for example for a tablet on the wall. The origin of the electricity, price, savings, next
  step and cheapest time window are left out. Devices and the expected solar power can still be shown.
- **Dark:** glowing lines on a dark background.
- **Simple:** plain tiles without motion.
- **List:** solar power, battery, grid and house below each other, on a dark background and without motion.
- **House view:** a photorealistic picture that changes by itself with the season and the time of day.

The **house view** has two more fields:

- **Building in the house view:** *House* or *Flat with a balcony*. Battery, heat pump and wallbox with a car appear in
  the picture as soon as you have set them up in the battery planner. The car is also there while it is on the road. The
  flat shows solar panels and the battery on the balcony, but no heat pump and no wallbox.
- **Weather service for the house view:** choose your weather service from Home Assistant, and the picture shows the
  current weather. Without one the sky is always clear. The winter picture always has snow, whatever the real weather.

If you switched on *Black and white (for e-ink displays)* when editing the card, you always see the *Standard* design,
whatever you choose under *Design*.

You can also [create your own design](designs.md) without any programming.

### Show devices separately

Under **Devices** you choose whether the card shows your heat pump, wallbox, other large consumers (for example a heating
rod) and household appliances. They have to be set up in the sidebar under *Battery planner → Devices*.

- **Do not show:** this is the setting at first.
- **Separately while they use electricity** or **Always separately:** every device gets its own circle or tile.
- **Only as a line of text below:** the devices appear as text below the picture. The house still shows the whole
  consumption.

If the card shows heat pump, wallbox and other large consumers separately, it subtracts their power from the house. If,
for example, the house needs 3 kW and the wallbox uses 2 kW of that, the house shows 1 kW. For household appliances such
as the dishwasher it only shows until when they run. Their consumption stays with the house. Washing machine, dryer and dishwasher have
symbols of their own: drum with water, warm air, glass with plate. The card recognizes them by the name, for example
“Dryer basement”, or by the details of the device. If you only see an empty drum, add the word with *Change appliance* in
the field *Name*.

With more than four devices, the card shows the three that use the most and adds up the others.

### Expected solar power

With **Show the expected solar power for today and tomorrow**, the card shows below the picture how much solar power is
forecast for the whole of today and for tomorrow. This needs a PV forecast, i.e. a prediction of your solar power, for
example from Forecast.Solar. You enter it in the sidebar under *Battery planner → Devices → PV system* in the field
*PV forecast*. Without it the line is left out.

**The card shows other values than your forecast service?** This is usually intended. The card shows the values the
battery planner plans with. Every day it compares the forecast with the power your panels really produced. After
about 7 days it has enough measurements and from then on keeps adjusting the forecast. How far the two are apart is
shown under *Battery planner → Diagnosis*.

If the value is much too low or much too high, check under *Battery planner → Devices → PV system*:

- Are the sensors of all panels the forecast is made for selected in *PV production*? If one is missing, the battery
  planner thinks the forecast is too high and lowers it too much.
- Are all forecasts for your panels selected in *PV forecast*, for example one for each side of the roof?
- Is the *PV forecast factor* under *Advanced settings* set to 1? The forecast is multiplied by this number.
  Another value is only right if the forecast also covers panels that are not connected to this battery: if only half of
  them belong to the battery, enter 0.5.

If you changed something in *PV production* or *PV forecast*, the comparison starts again by itself. Until there are
enough measurements, the card shows the forecast without the adjustment.

### What the card needs

The card reads the power sensors live from the settings of the integration (grid power, inverter output power, battery
AC charging power, PV production) – without any setup of its own. If a sensor is missing, it leaves out that part. Here
too there is *Black and white* for e-ink displays (arrows instead of colors, no motion or background).

The field *Font size of the texts above and below the picture* only changes these texts. The numbers and texts in the picture are part of the
graphic: they get larger when the card is wider. You set the width in the *Layout* tab when editing the card. If you need
large numbers, for example on the wall, choose the *Tablet* design.

Everything can be set in the card editor. You only need the following lines if you prefer to set up the card as text
(YAML):

```yaml
type: custom:smart-battery-planner-flow-card
entity: sensor.smart_battery_planner_action   # Action sensor of your instance
title: Power now            # optional
design: standard            # standard, tablet, dark, simple, list, house (house view) or the file name of your own design without .json
building: house             # house view: house or flat
weather: weather.home       # house view: your weather service, optional
show_devices: active        # active (while they use electricity), always or list
show_pv_forecast: true      # show the expected solar power
monochrome: false           # black and white for e-ink displays
font_size: 100              # font size of the texts above and below the picture in %
hide_background: false      # hide the sky in the background
hide_share: false           # hide the "House supplied by" shares
window_hours: 2             # run time for the cheapest time window in hours
hide_details: false         # hide price, state of charge, next step and time window
```

## More dashboard elements

For advanced users: mode and savings per month with the cards of Home Assistant. When adding a card, choose *Manual* at
the very bottom and paste the text:

```yaml
type: vertical-stack
cards:
  - type: entities
    entities:
      - select.smart_battery_planner_mode
      - sensor.smart_battery_planner_target_state_of_charge
      - sensor.smart_battery_planner_break_even_charging_price
      - sensor.smart_battery_planner_measured_efficiency
  - type: statistic
    entity: sensor.smart_battery_planner_savings_total
    period: { calendar: { period: month } }
    stat_type: change
    name: Savings this month
  - type: statistics-graph
    entities: [sensor.smart_battery_planner_savings_total]
    stat_types: [change]
    period: day
    days_to_show: 30
    chart_type: bar
```
