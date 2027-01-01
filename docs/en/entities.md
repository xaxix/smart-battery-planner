# Modes, entities and automations

**English** · [Deutsch](../de/entities.md) · [Back to the start page](../../README.md)

**Contents:** [Modes](#modes) · [Actions](#actions) · [Entities](#entities) · [Example automations](#example-automations)

## Modes

**Mode and action – what is the difference?** You set the *mode*: it says what the planner may do. The planner shows the
*action*: it says what the battery should do right now. The normal mode is **Automatic**, everything then runs by itself.

You change the mode in the sidebar under *Battery planner → Overview → Mode tile*.

| Mode | What happens | How long |
|---|---|---|
| **Automatic** | The plan is carried out: charge, hold, discharge – at the calculated times. | until you change it |
| **Recommend only** | The plan is calculated and displayed, nothing is switched. | until you change it |
| **Self-consumption (no grid charging)** | The battery only charges from solar power and supplies the house, as without the planner. | until you change it |
| **Charge now** | The battery charges from the grid immediately. Once it is full, it holds its energy. | until you change it – choose *Automatic* again afterwards |
| **Hold charge** | The energy stays in the battery, solar power keeps charging it. | until you change it |
| **Charge full once when cheapest** | The battery charges fully once, at the cheapest time of the next 24 hours. | then returns to *Automatic* by itself |

## Actions

The plan sets an **action** for every quarter of an hour:

| Action | Meaning |
|---|---|
| **Charge from grid** | The battery charges from the grid because electricity is cheap now. |
| **Hold** | The battery supplies nothing and saves its energy for more expensive hours. Solar power still goes to the house, the surplus charges the battery. |
| **Discharge** | The battery supplies the house. |
| **Feed in PV** | Solar power goes to the grid first, the battery charges later. Only with [grid friendly PV charging](strategy.md#grid-friendly-pv-charging) or if your [feed-in compensation changes during the day](strategy.md#changing-feed-in-compensation). |

## Entities

*Entities* are the sensors, switches and buttons the planner creates in Home Assistant. You find them under *Settings →
Devices & services → Smart Battery Planner*. If you just want to look something up, the sidebar is enough.

The middle column is for your own automations: the `*` stands for the name of your battery planner, usually
`smart_battery_planner`. The names follow the language of your Home Assistant.

| Name | ID | Meaning |
|---|---|---|
| **Mode** | `select.*_mode` | What the planner may do, see [Modes](#modes) |
| **Action** | `sensor.*_action` | What the battery should do right now. This is also the sensor you select in the cards. |
| **Charge from grid** | `binary_sensor.*_charge_from_grid` | “on” while the battery should charge from the grid |
| **Discharge allowed** | `binary_sensor.*_discharge_allowed` | “on” while the battery may supply the house |
| **Long absence** | `binary_sensor.*_long_absence` | “on” while the planner only uses the base load because of a long absence, i.e. the power your house always needs. Only exists if you have set up [Presence](setup.md#presence-and-vacation). |
| **Next grid charging** | `sensor.*_next_grid_charging` | When the next planned charging from the grid starts |
| **State of charge (planning)** | `sensor.*_state_of_charge_planning` | How full the battery is now, as used by the planner. Without a reading it is estimated. |
| **Target state of charge** | `sensor.*_target_state_of_charge` | How full the battery should be after the next planned charging |
| **Break-even charging price** ○ | `sensor.*_break_even_charging_price` | Up to this price charging currently pays off |
| **Current price** | `sensor.*_current_price` | Electricity price now |
| **Current feed-in compensation** | `sensor.*_current_feed_in_compensation` | What you are paid right now for a kWh of solar power that you feed into the grid. Only exists if the amount [changes during the day](strategy.md#changing-feed-in-compensation). |
| **Free power for the car** | `sensor.*_free_power_for_the_car`, `*_l1`, `*_l2`, `*_l3` | How many additional watts the car may draw right now. Only exists with a [limit for the grid import](devices.md#free-power-for-the-car). |
| **Cost of stored energy** | `sensor.*_cost_of_stored_energy` | What a kWh costs that you take out of the battery now |
| **Savings total** | `sensor.*_savings_total` | Savings since the setup or the last reset |
| **Savings today** | `sensor.*_savings_today` | Savings since midnight |
| **Savings from cheap charging** / **from PV** | `sensor.*_savings_from_cheap_charging`, `*_savings_from_pv` | Which part of the savings comes from cheap grid power and which from solar power |
| **Expected savings (plan)** | `sensor.*_expected_savings_plan` | What the current plan is expected to save compared with a house without a battery |
| **Measured efficiency** | `sensor.*_measured_efficiency` | How much of the charged electricity comes out again |
| **Efficiency used for planning** ○ | `sensor.*_efficiency_used_for_planning` | The value the planner currently uses |
| **Consumption forecast 24 h** ○ | `sensor.*_consumption_forecast_24_h` | Expected consumption of the next 24 hours |
| **PV forecast 24 h** | `sensor.*_pv_forecast_24_h` | Expected solar power of the next 24 hours |
| **PV forecast accuracy** | `sensor.*_pv_forecast_accuracy` | Measured solar power compared with the forecast: 100 % means it fits exactly, 80 % means there was less sun than predicted |
| **Reset savings** | `button.*_reset_savings` | Button: count the savings from zero again |
| **Measure efficiency anew** / **Compare PV forecast anew** | `button.*_measure_efficiency_anew`, `*_compare_pv_forecast_anew` | Buttons: start again, e.g. after replacing a device. If you change the sensors in the settings, this happens by itself. |

○ This sensor is switched off at first. To switch it on: *Settings → Devices & services → Smart Battery Planner →* click
the sensor → gear → **Enabled**.

## Example automations

Ready to copy for everyone who creates their own automations. The examples use the names of an instance called “Smart
Battery Planner”. If yours has a different name, adjust the part
`smart_battery_planner` – you find the correct names under *Settings → Devices & services → Smart Battery Planner*.
Replace `notify.notify` with your phone, e.g. `notify.mobile_app_your_phone`. Create a new automation, menu ⋮ → **Edit in
YAML** and paste.

### Message when charging from the grid

Reports the start of grid charging with price and target state of charge.

```yaml
alias: Battery charges from the grid
triggers:
  - trigger: state
    entity_id: binary_sensor.smart_battery_planner_charge_from_grid
    to: "on"
actions:
  - action: notify.notify
    data:
      message: >-
        The battery is now charging from the grid for
        {{ states('sensor.smart_battery_planner_current_price') }} €/kWh
        up to {{ states('sensor.smart_battery_planner_target_state_of_charge') }} %.
```

### Announce in the evening when the battery charges at night

A message at 9 pm if charging is planned within the next twelve hours.

```yaml
alias: Announce grid charging
triggers:
  - trigger: time
    at: "21:00:00"
conditions:
  - condition: template
    value_template: >-
      {% set t = states('sensor.smart_battery_planner_next_grid_charging') | as_datetime %}
      {{ t is not none and t < now() + timedelta(hours=12) }}
actions:
  - action: notify.notify
    data:
      message: >-
        Tonight the battery charges from
        {{ as_local(states('sensor.smart_battery_planner_next_grid_charging') | as_datetime).strftime('%H:%M') }}
        up to {{ states('sensor.smart_battery_planner_target_state_of_charge') }} %.
```

### Switch the plug in front of the charger

For batteries without a control of their own in the mode **“Recommend only”**: a smart plug in front of the charger
follows the recommendation.

```yaml
alias: Charger follows the plan
triggers:
  - trigger: state
    entity_id: binary_sensor.smart_battery_planner_charge_from_grid
actions:
  - action: >-
      switch.turn_{{ 'on' if is_state('binary_sensor.smart_battery_planner_charge_from_grid', 'on') else 'off' }}
    target:
      entity_id: switch.charger
```

### Charge the car with the free power

You need a [limit for the grid import](devices.md#free-power-for-the-car) and a wallbox whose charging current you can set in
Home Assistant.

The automation adjusts the charging current of the wallbox to the [free power](devices.md#free-power-for-the-car) every 30 seconds: up in
steps of 1 ampere, down in one step as far as necessary. If a reading is missing, the car charges with the smallest
current (6 amperes). The technology does not allow less.

**Important:**

- This automation does not stop charging. If your home uses a lot of power, the limit can be exceeded even with 6 amperes.
  The sensor then permanently shows a negative number. In this case stop charging yourself.
- While no car is charging, the current that is set rises with the free power. If you plug in the car then, it charges that
  fast at once, and the limit can be exceeded for a short time. If your wallbox has a sensor that shows whether the car is
  charging, add it under *And if* as a condition and set the charging current back to 6 amperes after charging.

How to paste an example is described [above](#example-automations). Then only change what is after the colon in the lines
under `variables`:

| Line | What goes there |
|---|---|
| `charging_current` | The name of the control for the charging current of your wallbox, not a number. It begins with `number.`. You find it under *Settings → Devices & services* at your wallbox: click the control, then the cogwheel |
| `phases` | `1` or `3`, depending on how many phases your car charges with |
| `highest` | The largest allowed charging current in amperes. It is in the manual of the wallbox, or ask the electrician who installed it |
| `reserve` | This many watts stay free, because meter and wallbox react with a short delay |
| `whole_home` | The sensor for the whole home. Usually you leave the line as it is. If you only entered a limit per phase, write `""` |
| `per_phase` | The sensors of the phases your car charges with, if you entered a limit per phase. What that looks like is shown below the table. Otherwise leave `[]` |
| `battery_first` | `true` if the battery should come before the car |

If your car charges with phase L1, the line `per_phase` reads like this, with three phases like the second line:

```text
per_phase: [sensor.smart_battery_planner_free_power_for_the_car_l1]
per_phase: [sensor.smart_battery_planner_free_power_for_the_car_l1, sensor.smart_battery_planner_free_power_for_the_car_l2, sensor.smart_battery_planner_free_power_for_the_car_l3]
```

The automation always follows the tightest limit. If 2,000 W are still free on the phase but only 100 W in the whole home,
the car does not charge faster.

```yaml
alias: Charge the car with the free power
triggers:
  - trigger: time_pattern
    seconds: "/30"
variables:
  charging_current: number.wallbox_charging_current
  phases: 1
  highest: 16
  reserve: 300
  whole_home: sensor.smart_battery_planner_free_power_for_the_car
  per_phase: []
  battery_first: false
  # Do not change anything below.
  now_a: "{{ states(charging_current) | float(6) }}"
  free: >-
    {% set values = namespace(all=[]) %}
    {% for s in [whole_home] + per_phase if s %}
      {% set watts = state_attr(s, 'battery_first') if battery_first else states(s) %}
      {% set share = phases if s == whole_home else 1 %}
      {% set values.all = values.all + [(watts | float(-99999) - reserve) / share] %}
    {% endfor %}
    {{ values.all | min if values.all else -99999 }}
  more: "{{ (free / 230) | round(0, 'floor') }}"
  new: "{{ [6, [highest, now_a + [1, more] | min] | min] | max | int }}"
conditions:
  - condition: template
    value_template: "{{ has_value(charging_current) and new != now_a }}"
actions:
  - action: number.set_value
    target:
      entity_id: "{{ charging_current }}"
    data:
      value: "{{ new }}"
```

### Message when the battery no longer reports its state of charge

Reports when the integration has been planning without a real state of charge for 30 minutes – e.g. because the battery is
empty and switched itself off, or because the cloud is not reachable.

```yaml
alias: Battery without state of charge
triggers:
  - trigger: state
    entity_id: sensor.smart_battery_planner_state_of_charge_planning
    attribute: source
    to:
      - estimated
      - assumed
    for: "00:30:00"
actions:
  - action: notify.notify
    data:
      message: The battery has not reported a state of charge for 30 minutes.
```

### Report the savings of the day

The savings of the day shortly before midnight.

```yaml
alias: Savings of the day
triggers:
  - trigger: time
    at: "23:55:00"
actions:
  - action: notify.notify
    data:
      message: >-
        The battery saved
        {{ states('sensor.smart_battery_planner_savings_today') }} € today.
```

Start household appliances at the cheapest time: see [household appliances](appliances.md#let-the-appliance-start).
