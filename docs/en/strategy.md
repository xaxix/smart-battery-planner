# Strategy

**English** · [Deutsch](../de/strategy.md) · [Back to the start page](../../README.md)

The planner always looks for the plan with the lowest electricity costs. Under *Configure → Strategy* you can add fixed
rules:

| Option | Effect | Default |
|---|---|---|
| **Minimum price advantage** | A stored kWh must save at least this much (after losses) for the battery to charge. Covers the wear of the battery and prevents charging cycles for a few tenths of a cent. | 1 ct/kWh |
| **Always charge below** | At prices up to this threshold the battery is charged fully – in the cheapest quarters of an hour of that period. Empty = off. | off |
| **Charge fully at negative prices** | Same as above for prices below 0 ct/kWh, preferably in the most negative quarters of an hour. | on |
| **Fill up when cheap** | Additionally fills the battery up to the maximum state of charge: *When charging, fill up* – every planned grid charge ends with a full battery; *Cheapest hours of the day* – in the cheapest x hours of each day (default 3 h); *Well below average* – when the price is at least x % below the average of the next 24 hours (default 20 %). It always charges in the cheapest parts. | off |
| **Consumption margin** | The plan expects this much more consumption than learned and charges accordingly more – a reserve in case the consumption turns out higher. The consumption forecast itself stays unchanged. | 0 % |
| **Regular full charge** | Charge up to the maximum state of charge once every so many days – in the cheapest window or with sun. LFP batteries only calibrate their state of charge display close to 100 %. A full charge in everyday use counts; the *Diagnosis* shows when the battery was last full and when the next charge is due. | 0 (off) |
| **Use measured efficiency** (section Battery) | Off: your entered value always applies, the measured one is only displayed. | on |

> **Tip:** Consumer prices including grid fees (e.g. Tibber) rarely become negative, even if the day-ahead price does.
> For “particularly cheap” use the threshold *Always charge below*.

## Charge more than the plan calculates

The plan charges exactly as much as pays off after losses. This is how you get more reserve:

- **A few percent more:** *Consumption margin*, e.g. 10 %.
- **If it charges, then fully:** *Fill up when cheap → When charging, fill up*.
- **Full every day:** *Fill up when cheap → Cheapest hours of the day*.
- **Just once:** mode *Charge full once when cheapest*, e.g. before a day with high consumption. It then returns to
  *Automatic* by itself.

## Grid friendly PV charging

If the sun will fill the battery anyway, it does not matter to you *when* it is charged – but it does matter to the
grid. With this option PV power goes **to the grid first when it is needed there**, and the battery charges in the hours
when there is plenty of power in the grid (often around noon).

The **Grid signal** decides how this is recognized:

- **Day-ahead price (default):** low prices indicate a surplus of electricity, high prices a shortage. The battery charges
  in the cheapest sunny hours, in the more expensive ones PV is fed in.
- **Own PV peak:** the battery takes the hours with your largest own surplus – this mainly relieves the local grid.
- **Own sensor:** e.g. a grid traffic light or a green power index with a forecast in its attributes.

**So that the battery still gets full:** PV is only fed in early if the PV forecast until the evening covers the
necessary energy **plus the reserve** (default 30 %). Every 5 minutes this is recalculated with the real state of charge;
if there is less sun than predicted, the battery charges immediately.

**Required:** PV forecast, PV production sensor and a controllable discharge power.
