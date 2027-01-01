# Roadmap

**English** · [Deutsch](../de/roadmap.md) · [Back to the start page](../../README.md)

This page shows what comes next for the Smart Battery Planner. The list follows user feedback and can change. There
are no fixed dates. What is already finished is in the [changelog](../../CHANGELOG.md) (in German). *Details* leads to
the exact description on GitHub, where you can also join the discussion.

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
