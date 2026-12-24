# Modes, entities and automations

**English** · [Deutsch](../de/entities.md) · [Back to the start page](../../README.md)

**Contents:** [Modes](#modes) · [Actions](#actions) · [Entities](#entities) · [Example automations](#example-automations)

## Modes

With the **mode** (`select.*_mode`) you decide what the integration may do:

| Mode | What happens |
|---|---|
| **Automatic** | The plan is carried out: charge, hold, discharge – at the calculated times. |
| **Recommend only** | The plan is calculated and displayed, nothing is switched. |
| **Self-consumption (no grid charging)** | The battery only charges from PV and supplies the house – as without the integration. |
| **Charge now** | Charge from the grid immediately until the maximum state of charge is reached. |
| **Hold charge** | The stored energy stays in the battery, PV keeps charging it. |
| **Charge full once when cheapest** | Charges once in the cheapest window of the next 24 hours up to the maximum state of charge – the window is as long as state of charge, capacity and charging power require. After that it returns to *Automatic* by itself. |

## Actions

The plan consists of **actions** per quarter of an hour (sensor `sensor.*_action`):

| Action | Meaning |
|---|---|
| **Charge from grid** | The battery charges from the grid because electricity is cheap now. |
| **Hold** | The battery supplies nothing and saves its energy for more expensive hours. PV power still goes to the house, the surplus charges the battery. |
| **Discharge** | The battery supplies the house. |
| **Feed in PV** | Only with grid friendly charging: PV power goes to the grid first, the battery is charged later. |

## Entities

| Entity | Meaning |
|---|---|
| `select.*_mode` | Operating mode, see [Modes](#modes) |
| `sensor.*_action` | Current action; carries the plan for cards and automations |
| `binary_sensor.*_charge_from_grid` | “on” while the battery should charge from the grid – for your own automations |
| `binary_sensor.*_discharge_allowed` | “on” while the battery may supply the house |
| `sensor.*_next_grid_charging` | Start of the next planned grid charging |
| `sensor.*_state_of_charge_planning` | State of charge the integration plans with – from the state of charge sensor, the second sensor or estimated (attribute `source`) |
| `sensor.*_target_state_of_charge` | Planned state of charge at the end of the next charging block |
| `sensor.*_break_even_charging_price` | Up to this price charging currently pays off – disabled by default |
| `sensor.*_current_price` | Electricity price now |
| `sensor.*_cost_of_stored_energy` | What the energy in the battery cost on average |
| `sensor.*_savings_total`, `*_savings_today` | Savings in total (since setup or the last reset, attribute `last_reset`) and today |
| `button.*_reset_savings` | Count the savings anew from now on (e.g. after changing the setup) |
| `button.*_measure_efficiency_anew`, `*_compare_pv_forecast_anew` | Start the efficiency measurement or the PV forecast comparison anew – also happens automatically when you change the corresponding sensors |
| `sensor.*_savings_from_cheap_charging`, `*_savings_from_pv` | Savings by origin of the energy |
| `sensor.*_expected_savings_plan` | What the current plan saves compared with “without battery” |
| `sensor.*_measured_efficiency`, `*_efficiency_used_for_planning` | Measured and used efficiency (the second one disabled by default) |
| `sensor.*_consumption_forecast_24_h`, `*_pv_forecast_24_h` | Basis of the plan (the consumption forecast disabled by default) |
| `sensor.*_pv_forecast_accuracy` | Measured PV energy in % of the forecast (last weeks); attributes: collected days, whether the adjustment is active, correction per hour of the day |

The part `*` is the name of your instance, e.g. `smart_battery_planner`. The names follow the language of your Home
Assistant. Enable sensors that are disabled by default under *Settings → Devices & services → Smart Battery Planner →*
click the sensor → gear → **Enabled**.

## Example automations

The examples use the names of an instance called “Smart Battery Planner”. If yours has a different name, adjust the part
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
