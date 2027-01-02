# Roadmap

**English** · [Deutsch](../de/roadmap.md) · [Back to the start page](../../README.md)

This page shows what comes next for the Smart Battery Planner. The list follows user feedback and can change. There
are no fixed dates. What is already finished is in the [changelog](../../CHANGELOG.md) (in German). *Details* leads to
the exact description on GitHub, where you can also join the discussion.

## Version 2.3 – planned

- **Set up other popular cards with ease:** many people use the cards *Power Flow Card Plus* (power right now) or
  *Energy Flow Card Plus* (energy of a period, for example today) in their dashboard. So far you have to find every
  sensor for them yourself. In the future you copy a ready-made text from the sidebar that already contains your sensors
  and paste it into the dashboard. The cards are made by the developer flixlix and are not part of the battery planner;
  you install them yourself through HACS first. [Details](https://github.com/xaxix/smart-battery-planner/issues/14)

- **Values right at the heat pump and wallbox:** the design *House view* of the [energy flow](cards.md#energy-flow-card)
  card shows both devices in the picture, but their consumption is shown below it. In the future it is shown right at the
  device, as with grid, solar panels, home and battery. [Details](https://github.com/xaxix/smart-battery-planner/issues/15)

- **Fair comparison with the timer:** the [balance](sidebar.md#balance) compares the planning with a simple timer that
  always charges in the cheapest hours of the day. The timer already knows the solar power of the next 24 hours, because
  it is calculated afterwards. The battery planner had to estimate it beforehand. So
  far the timer can therefore look a little too good. In the future both use the same solar forecast.
  This applies from the update to 2.2 on, because only then does the battery planner start to keep its
  forecasts for this. [Details](https://github.com/xaxix/smart-battery-planner/issues/13)

- **See where the measurements come from:** the overview in the [sidebar](sidebar.md) shows the *Measured efficiency*
  (how much of the charged energy comes back out of the battery) and how well the *PV forecast* matches reality. In the
  future you tap on them and see the single measurements with date and kWh: for the efficiency, how much
  energy went into the battery and came back out. For the PV forecast, forecast and production
  are shown side by side for every day. With several batteries or PV systems you switch between *Total* and a single
  device. [Details](https://github.com/xaxix/smart-battery-planner/issues/16)

## Under review

New ways of forecasting and planning first run silently: the planner calculates them on the side
and compares them with what really happened. This does not change anything for your battery. A new way is only
switched on once it has proven to be better.

- **Reserve for cloudy days:** the forecast for solar power is sometimes wrong. The planner compares many options for
  when and how much to charge. If two cost almost the same, it could choose the one that leaves more energy in the
  battery, in case there is less sun than expected. It has been running silently since version 2.2.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/4)

## Your idea

Post it in the
[forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
or open an [issue](https://github.com/xaxix/smart-battery-planner/issues) on GitHub. A short description of your system
and what you are missing helps most.
