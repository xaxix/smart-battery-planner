# Several batteries

**English** · [Deutsch](../de/multiple-batteries.md) · [Back to the start page](../../README.md)

Add the planner once more for each battery: *Settings → Devices & services → Add integration → Smart Battery Planner*. Each
of these entries is called an *instance* and has its own sensors, its own plan and its own savings.

If all batteries are connected to the **same grid meter**, pay attention to these fields:

- Split the **Share of household consumption** (*Settings → Household consumption → Advanced settings*), e.g. 50 %
  each. Each battery then plans its part of the consumption, and the zero export is split as well.
- **[Limit the grid import](devices.md#limit-the-grid-import):** Enter the same limit for every battery. Each one then
  only takes its share of what is still free.
- In every instance add **all** inverters under *Devices*, so that the household consumption is learned correctly. Its own
  inverter comes first: only the first one is controlled.
- As **PV forecast** select in each instance the entries of the panels that charge this battery. If you only have one
  forecast for all panels, split it with the *PV forecast factor*, e.g. 0.5 for one half.
- Enter switches and power settings of a battery **only in its own instance**, otherwise two planners control the same
  device.

For the total savings, use the helper *Combine the state of several sensors* (sum) with the *Savings total* sensors.

> **Tip:** Several inverters or PV systems on **one** battery do not need an instance of their own. Add them as further
> devices under *Battery planner → Devices*, see [Change it later](setup.md#change-it-later).
