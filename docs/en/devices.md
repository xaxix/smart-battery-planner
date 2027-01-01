# Recommended settings

**English** · [Deutsch](../de/devices.md) · [Back to the start page](../../README.md)

These examples show which sensor or switch of your device belongs in which field. Set up devices of other manufacturers
following the same pattern. Your device is missing? Start with [other batteries](#other-batteries).

**Where are the fields?** In the sidebar under *Battery planner → Devices* at the respective device, see [All
fields](setup.md#all-fields). During the first setup they are together in the step *Measuring & control*. You find the
names of your sensors under *Settings → Devices & services* at the device. *Mode selection* always means the operating
mode of your battery, not the mode of the planner. Words such as *hold* or *zero export* are explained in the
[glossary](setup.md#glossary).

**Contents:** [EcoFlow PowerStream with Delta/River](#ecoflow-powerstream-with-deltariver) ·
[Hybrid inverter](#hybrid-inverter-with-battery) · [Other batteries](#other-batteries) ·
[Recommendations only](#recommendations-only-your-own-automations) · [Cloud batteries](#cloud-batteries) ·
[Solar power while holding](#solar-power-while-holding) · [Add your device](#add-your-device)

## EcoFlow PowerStream with Delta/River

Battery and inverter come to Home Assistant through the integration `ecoflow_cloud`. The two smart plugs are not
mandatory, but make control and measurement much better. This installation is also shown in the [setup
diagram](setup.md#what-goes-where).

**Answers in the assistant:** *Power station or battery with a micro inverter*, integration of the battery *EcoFlow
Cloud*, integration of the grid meter e.g. *Shelly*, select the smart plug in front of the battery and the one at the
inverter. The fields below are then pre-filled.

**Battery**

| Field | Entity |
|---|---|
| Battery state of charge | *Main Battery Level* of the Delta/River |
| Second state of charge sensor | *Battery Charge* of the PowerStream |
| Estimate state of charge during outages | on |
| Minimum state of charge | 0 % – 0 % in the EcoFlow app as well (see below) |
| Wake up battery after connection loss | on (switches the Delta/River on again at 0 %) |

The Delta/River occasionally loses its cloud connection and then leaves its old value in place. With the PowerStream as
second sensor, the integration uses the value of the Delta/River as long as it reports, and changes to the PowerStream
when the Delta/River has been silent for more than 30 minutes. At night, when the PowerStream is offline too (it then
reports 0), it calculates the state of charge from the measurements of the smart plugs.

**Why 0 % as minimum state of charge?** A Delta/River that has lost its cloud connection often finds its way back into
the Wi-Fi only after it has switched off completely and restarted. With a minimum state of charge (e.g. 5 %) it stays
on but offline – and does not come back. At 0 % it runs empty and switches off, and *Wake up battery after connection
loss* restarts it including its Wi-Fi by switching on charging for 20 seconds.

**Control** (*Battery planner → Devices → Battery* and *→ Inverter*)

| Device | Field | Entity | Effect |
|---|---|---|---|
| Battery | Grid charging switch | smart plug in front of the AC input of the Delta/River | grid charging on/off |
| Battery | Grid charging power | *AC Charging Power* of the Delta/River | power while charging from the grid |
| Inverter | How is the inverter controlled? | *Switch the operating mode* | shows the *Mode selection* |
| Inverter | Discharge power | *Custom Load Power* of the PowerStream | supply to the house |
| Inverter | Mode selection | *Power supply mode* of the PowerStream | store or supply |
| Inverter | Discharge power mode *(Advanced settings)* | *Follow grid meter (zero export)* | supply follows the consumption |
| Inverter | Minimum time between changes *(Advanced settings)* | 30 s | goes easy on the EcoFlow cloud |

> **Tip:** Remove the link to a smart meter from the PowerStream in the EcoFlow app. Otherwise the PowerStream follows
> the meter itself and overwrites the power that the integration sets.

**Assign mode options** (*Power supply mode*)

| Action | Option |
|---|---|
| Charge from grid | *Prioritize power storage* |
| Hold (battery supplies nothing) | *Prioritize power supply* |
| Discharge | *Prioritize power supply* |
| Feed in PV | *Prioritize power supply* (or empty) |

This is how both controls work together: in the mode *Prioritize power supply* the PowerStream supplies the configured
*Custom Load Power* – first from PV, then from the battery. While **holding**, the integration sets this power to at
most the current PV power (0 W at night): the sun supplies the house, the surplus charges the battery and the stored
energy is kept for later. While **charging from the grid**, *Prioritize power storage* stores the energy in the battery.

**Measuring** (*Battery planner → Devices*)

| Device | Field | Entity |
|---|---|---|
| Grid meter | Grid power | power at the main meter (e.g. Shelly 3EM) |
| Inverter | Inverter output power | *Inverter Output Watts* of the PowerStream or a smart plug at the PowerStream – the sensor should have been delivering values for a while (see *Diagnosis → History for learning*) |
| Battery | Battery AC charging power | power of the plug in front of the AC input of the Delta/River |
| Battery | Grid charged energy *(Advanced settings)* | energy counter of the same plug |
| Battery | Battery charged / discharged energy *(Advanced settings)* | *Cumulative Energy Charge* / *Discharge* of the Delta/River |
| PV system | PV production | *Solar 1 Watts* and *Solar 2 Watts* of the PowerStream (select both, they are added up) |
| PV system | PV forecast | Forecast.Solar entry of the balcony panels |

## Hybrid inverter with battery

With a hybrid inverter, solar panels and battery are connected to the same, permanently installed device.

| Field | Typical entity |
|---|---|
| Battery state of charge | state of charge of the battery in percent (often “SoC”) |
| Grid charging switch or power | “Grid charge” switch or a number for the charging power |
| Discharge power | how much the battery may supply at most (e.g. Huawei “Maximum discharging power”) |
| Mode selection | operating mode (e.g. “Self use”, “Force charge”, “Backup”) |
| Battery power (hybrid inverter) *(Devices → Inverter → Advanced settings)* | charging/discharging power of the battery (e.g. Sungrow “Battery power”) |
| Inverter output power | only the PV power of the inverters, without the battery |
| PV production | the same PV power (or the DC power of the panels) |

With a hybrid inverter the battery is not connected through a smart plug of its own. Enter the **Battery power** so
that household consumption, the *Energy flow* card, the state of charge estimate and the balance see the charging and
discharging. If your inverter has a “Grid charge” switch of its own, choose *Own switch or charging power* under
*Battery planner → Devices → Battery* at *How is the battery charged from the grid?*, otherwise you do not see the
field for it.

Look at the battery power sensor in the evening while the battery supplies the house: if it shows a minus, switch on
**Battery power is negative when discharging**. Add further inverters (micro inverters too) as devices of their own,
see [Change it later](setup.md#change-it-later).

For **Discharge power**, a setting that limits only the battery is best. While *holding* (the battery supplies nothing
and saves its energy for later) the planner sets it to 0 W. Solar power still goes to the house. If there is only a
limit for the whole inverter, answer the question under [Solar power while holding](#solar-power-while-holding) with
*Yes*.

Mode options: *Charge from grid* → force charge or grid charge, *Discharge* → self use. If you have filled in
*Discharge power*, choose self use for *Hold* too. If it is empty, choose backup or storage there.

## Other batteries

| Field | What to look for | Required? |
|---|---|---|
| Battery state of charge | sensor in %, often “State of charge”, “Battery level” or “SoC” | yes |
| Grid charging switch | “charge” switch of the battery or a smart plug in front of the charging cable (not if the battery supplies the house through the same cable) | only for control |
| Discharge power | adjustable number in W, often “Output”, “Feed-in power” or “Load power” | only for control |
| Mode selection | list of operating modes such as “Self use” | only if available |
| Grid power | power in W at the main meter | recommended |
| Inverter output power | power in W that goes to the house; from the inverter or a smart plug | recommended |
| Battery charged / discharged energy | two counters in kWh that only increase | recommended for the savings |

If you do not find anything for control, choose [recommendations only](#recommendations-only-your-own-automations).

## Solar power while holding

While *holding*, the battery supplies nothing and saves its energy for later. For that the planner adjusts the
*discharge power*. What it has to set there depends on whether your solar power runs through the same control. That is
why every PV system has the question **“Does the discharge power also limit this solar power?”**:

| Answer | Fits if … | While holding |
|---|---|---|
| *Yes, this solar power too* | the panels are connected to the device the planner controls, and in total it supplies only as much as is set. Example: panels and power station on an EcoFlow PowerStream | the planner lets through as much as the panels produce right now |
| *No, only the battery* | the panels have an inverter of their own, or the control only limits the battery, as with most hybrid inverters | the planner sets 0 W, solar power reaches the house anyway |
| *I don't know / detect automatically* | you are not sure | the planner detects it if it can. Otherwise it assumes *Yes* |

**Do you have to do anything?** Usually not. In these cases the planner detects the answer itself:

- The installation is set to a hybrid inverter: *No*.
- The installation is set to a power station with a micro inverter, and there is only one PV system: *Yes*.
- In Home Assistant the sensors of the panels belong to the same device as the discharge power: *Yes*.

You then find the question under *Battery planner → Devices → PV system → Advanced settings*. Otherwise it is shown
directly at the PV system, and a note appears under *Battery planner → Diagnosis* until you have chosen *Yes* or *No*.

**Several PV systems:** If you have, for example, panels at the power station and others on the roof, add them one by
one and answer the question for each. While holding, the planner then only lets through the solar power of the systems
with *Yes*. If the sensors of both are in one common PV system so far, remove the sensors of the roof panels there.
Then add a [second PV system](setup.md#change-it-later) under *Battery planner → Devices* and enter them there.

**Try it if you are not sure:** This is only useful for panels that are connected to the same device as the battery.
With an inverter of their own it is always *No*. Wait until the sun is shining, then:

1. In the *Overview* of the battery planner set the mode to *Recommend only*. It then does not change anything.
2. Under *Battery planner → Devices → Inverter* look up what is entered at *Discharge power* and at *Inverter output
   power*. Search for both under *Settings → Devices & services → Entities*.
3. Set the discharge power there to 0 W and wait a few minutes.
4. If the inverter output power drops to almost 0 W, choose *Yes*. If it still shows the solar power, choose *No*.
5. Set the mode back to *Automatic*.

## Limit the grid import

If car and battery charge at the same time, this can overload the grid connection of your home, in the worst case a
fuse blows. You can enter a limit for this, for example 7 kW. If your home draws more from the grid, the planner
charges the battery from the grid more slowly or pauses. Solar power keeps charging it. Without a charging station for
the car (wallbox) or other large consumers you usually do not need the limit.

**Important: the limit does not replace the fuses in your home.** Only the battery is slowed down, not the car or
other devices. If they alone need more, the limit is exceeded all the same. The planner also reacts only when your
grid meter reports a new value. An electrician can tell you which value suits your connection.

How to do it: open *Battery planner → Devices → Grid meter → Advanced settings* in the sidebar, enter the value in kW
at **Highest grid import (whole home)** and save. After that *Battery planner → Diagnosis* shows a note that begins
with “Grid import limited”. To get rid of the limit, empty the field.

What happens then:

- **When planning:** in every quarter of an hour the planner only charges as much as fits next to the expected
  consumption. It charges the rest in other cheap hours. If there are not enough of them, the battery does not get
  quite as full.
- **When charging:** with every new value of the grid meter it checks how much is still free. It stays about 100 W
  below your limit. If it gets too much, the battery charges more slowly at once. It only charges faster again when
  enough has been free for about a minute.
- **If there is not enough room at all**, charging pauses. It continues when enough has been free for five minutes.
  This keeps things from switching back and forth. If your charging power cannot be set, for example with a plug that
  only knows on and off, there is only full charging or a pause.
- **If the grid meter reports no value for more than two minutes**, charging pauses until it is back.

*Diagnosis* shows whether the limit is slowing down charging right now and how much power is still free.

### Limit per phase

In many homes the power arrives through three lines, the phases L1, L2 and L3. Each supplies some of the devices. If
car and battery are connected to the same phase, it can be overloaded although the whole home is still below its
limit. There are three more fields in the same place for this. You only need them if your grid meter reports a value
of its own for each phase in Home Assistant:

| Field | What to enter |
|---|---|
| Grid power per phase (L1, L2, L3) | the three sensors that show how much comes from the grid through each phase right now, in this order |
| Highest grid import per phase | the limit in kW, it applies to each of the three phases |
| Phase of the battery | the phase the battery charges from. If you do not know it, leave *I don't know*, then the phase carrying the most power right now always counts. *All three evenly* only fits if your battery is permanently connected to three phases, not with a normal socket |

The limit for the whole home and the limit per phase apply at the same time. You can also use only one of the two.

### Free power for the car

If you have entered a limit as described above, the sensor **Free power for the car** shows how many additional watts the car may draw from
the grid right now without exceeding the limit. Example: the limit is 7 kW and your home currently draws 5 kW. The sensor
then shows 2,000 W. Better do not use all of it, a small distance never hurts. If the number is negative, your home already draws
too much and the car should charge more slowly. With a limit per phase the sensor also exists for L1, L2 and L3. You find
it under *Settings → Devices & services → Smart Battery Planner*.

- **The car comes first:** if the battery is charging from the grid, its charging power counts as free. If the car takes
  it, the battery charges more slowly by itself.
- **The battery comes first:** if the car should wait until the battery is done, use the value *If the battery comes
  first* instead. You see it when you click the sensor.

The planner does not control the car itself. The sensor is meant for your own automation or for the software of your
wallbox. An example to copy is under [charge the car with the free power](entities.md#charge-the-car-with-the-free-power).

## Recommendations only, your own automations

During the setup choose *Recommendations only, no control* and leave the fields for control empty. Then choose the
mode **“Recommend only”** and use the sensors **“Charge from grid”** and **“Discharge allowed”** (both only know “on”
and “off”) in your own automations. Example: an automation switches on the plug in front of the charger while “Charge
from grid” is on. It is ready to copy under [Switch the plug in front of the
charger](entities.md#switch-the-plug-in-front-of-the-charger).

## Cloud batteries

Some devices only talk to Home Assistant through the internet, using the manufacturer's *cloud*. Power stations such as the
EcoFlow Delta or River with a micro inverter (e.g. PowerStream) belong to them, sometimes
report late and switch off completely when they are empty. The integration is prepared for that – useful for all
batteries connected through a cloud:

- **State of charge despite a lost connection:** a second state of charge sensor (e.g. the one of the micro inverter)
  steps in; without any value the integration calculates the state of charge from the measurements of the smart plugs.
  It recognizes old values that got stuck.
- **Planning without any state of charge:** after a restart with an empty battery that switched itself off, the
  integration plans as if it were empty – and charges as soon as that pays off.
- **Wake up an empty battery:** with *Wake up battery after connection loss* (*Battery planner → Devices → Battery →
  Advanced settings*) the integration briefly switches on grid charging when no state of charge arrives any more.
  After 10 minutes without a value it charges for 20 seconds, at most 3 times, 30 minutes apart.
- **Zero export through the micro inverter:** the supply to the house follows the grid meter. While *holding*, solar
  power still goes to the house and the stored energy is kept for later.
- **Switch the operating mode:** the integration changes a mode selection such as “prioritize storage” / “prioritize
  supply” according to the plan.
- **Grid charging through a smart plug** in front of the AC input – fast and independent of the cloud; its measurement
  shows exactly how much was charged from the grid.
- **Easy on the cloud:** it only switches when something changes and with an adjustable minimum time in between.

> **Tip:** Enter the same minimum state of charge in the integration and in the manufacturer's app, so that the plan
> uses the energy that is really available. **Exception:** some batteries (e.g. EcoFlow Delta) only reconnect after
> switching off completely and restarting. Only for these, enter 0 % in both places and switch on *Wake up battery
> after connection loss*.

The sensor **State of charge (planning)** shows the value the integration is currently planning with. Its attribute
`source` names the origin: `sensor`, `fallback` (second sensor), `estimated`, `stale` (last value, bridged briefly) or
`assumed` (no value, assumed to be empty).

## Add your device

Your device works well with the battery planner? Help others with your settings:

1. Copy the template below and enter which entity belongs in which field.
2. Send it as a pull request for this page or post it in the
   [forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372).

```markdown
## Manufacturer and model

Integration in Home Assistant: `name_of_the_integration`

| Field | Entity |
|---|---|
| Battery state of charge | |
| Grid charging switch / Grid charging power | |
| Discharge power | |
| Mode selection | |
| Grid power | |
| Inverter output power | |

Mode options: Charge from grid → … · Hold → … · Discharge → …

Special features: …
```
