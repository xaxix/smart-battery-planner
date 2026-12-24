# Several batteries

**English** · [Deutsch](../de/multiple-batteries.md) · [Back to the start page](../../README.md)

Create an instance of its own for each system (*Add integration → Smart Battery Planner*). Each instance has its own
entities, its own plan and its own savings.

If several systems share **one grid meter**:

- Split the **Share of household consumption** (section *Measurement & forecast*), e.g. 50 % each. Each battery then plans
  its part of the consumption, and the zero export is split as well.
- Under **Inverter output power** select **all** inverters in every instance, so that the household consumption is learned
  correctly.
- As **PV forecast** select in each instance the entries of the panels that charge this system – or split the total
  forecast with the *PV forecast factor*.
- Each control entity belongs to exactly one instance; the assistant only suggests batteries that are not yet assigned to
  an instance.

For the total savings, use the helper *Combine the state of several sensors* (sum) with the *Savings total* sensors.

> **Tip:** Several inverters or PV strings on **one** battery do not need an instance of their own: in *Inverter output
> power*, *PV production*, *Battery AC charging power* and *Battery power* you can select several sensors, they are added
> up.
