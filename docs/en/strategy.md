# Strategy

**English** · [Deutsch](../de/strategy.md) · [Back to the start page](../../README.md)

The planner finds the plan with the lowest electricity costs by itself. **You do not have to set anything here.** If you
like, add rules in the sidebar under *Battery planner → Settings → Strategy*:

| Option | Effect | Default |
|---|---|---|
| **Minimum price advantage** | You have to save at least this much per kWh for the battery to charge. With 1 ct it only charges if every kWh earns you at least 1 ct later, storage losses already deducted. This makes up for the wear of the battery. | 1 ct/kWh |
| **Always charge below** | As long as electricity costs no more than this, the battery is charged fully, in the cheapest quarters of an hour of that time. Empty = off. | off |
| **Charge fully at negative prices** | Same as above for prices below 0 ct/kWh, preferably in the most negative quarters of an hour. | on |
| **Fill up when cheap** | Charges more than the plan considers necessary. There are three ways, see [below](#fill-up-when-cheap). | off |
| **Consumption margin** | The plan expects this much more consumption than learned and charges accordingly more – a reserve in case the consumption turns out higher. The consumption forecast itself stays unchanged. | 0 % |
| **Regular full charge** | Charge up to the maximum state of charge once every so many days – in the cheapest window or with sun. Many batteries (cell type LFP, see the data sheet) only show their state of charge correctly if they are completely full now and then. If the display jumps, try 14 days. A full charge in everyday use counts; the *Diagnosis* shows when the battery was last full and when the next charge is due. | 0 (off) |
| **Use measured efficiency** (section Battery) | Off: your entered value always applies, the measured one is only displayed. | on |

> **Tip:** Consumer prices including grid fees (e.g. Tibber) rarely become negative, even if the day-ahead price does.
> For “particularly cheap” use the threshold *Always charge below*.

### Fill up when cheap

- ***When charging, fill up*:** if the planner charges from the grid anyway, it fills the battery completely.
- ***Cheapest hours of the day*:** the battery is filled every day in the cheapest hours, even if the plan does not
  consider it necessary. The default is 3 hours.
- ***Well below average*:** it is filled when the price is well below the average of the next 24 hours. The default is
  20 %.

Charging more than planned usually costs a little more, but gives you a reserve.

## Charge more than the plan calculates

The plan charges exactly as much as pays off after losses. This is how you get more reserve:

- **A few percent more:** *Consumption margin*, e.g. 10 %.
- **If it charges, then fully:** *Fill up when cheap → When charging, fill up*.
- **Full every day:** *Fill up when cheap → Cheapest hours of the day*.
- **Just once:** mode *Charge full once when cheapest*, e.g. before a day with high consumption. It then returns to
  *Automatic* by itself.

## Changing feed-in compensation

You are paid for solar power that you feed into the grid, the *feed-in compensation*. Most people get a fixed amount, but
in some contracts it changes during the day. In that case open *Battery planner → Settings → Electricity price* in the
sidebar, switch **Feed-in compensation** to *Amount changes during the day (sensor)* and save. The field for the sensor of
your electricity supplier then appears. Your fixed amount is remembered.

- **Feed in or store:** if the compensation is high right now and there will be enough sun later, the planner sends the
  solar power to the grid now and charges the battery afterwards. It only does this if it earns at least 1 ct per kWh
  more. It does not sell energy from the battery.
- **What this needs:** the planner has to be able to send solar power past the battery. This works if it can set
  how much power the battery supplies to the house and your solar panels are connected to the same device as the battery. *Battery planner → Diagnosis* shows
  whether this is the case for you. If not, solar power charges the battery first, as before.
- **Savings and balance** always use the amount that applied at that time. In the [balance](sidebar.md#balance) this
  counts from the day you select the sensor.
- **Missing amounts:** if the sensor does not know the coming hours yet, the planner uses the amount of the same time the
  day before. If it does not know that either, it uses the average of the known amounts. If the sensor only shows the current amount, it counts for all
  hours. If it shows nothing at all, your fixed amount counts. *Diagnosis* shows this as well.

## Grid friendly PV charging

“Grid friendly” means: it helps the power grid. **It usually does not save you money.** Leave the option off if this is not
important to you.

On sunny days the battery gets full anyway. It then does not matter to you *when* it stores solar power, but it does matter
to the grid. With this option solar power goes **to the grid first as long as it is needed there**. The battery charges in
the hours when there is plenty of power in the grid, often around noon.

The **Grid signal** decides how this is recognized:

- **Day-ahead price (default):** low prices indicate a surplus of electricity, high prices a shortage. The battery charges
  in the cheapest sunny hours, in the more expensive ones PV is fed in.
- **Own PV peak:** the battery charges in the hours when your panels have the most to spare. This mainly relieves the power
  lines in your neighborhood.
- **Own sensor:** a sensor that shows when there is plenty of power in the grid, including the coming hours, e.g. a green
  power index.

**So that the battery still gets full:** PV is only fed in early if the PV forecast until the evening covers the
necessary energy **plus the reserve** (default 30 %). Every 5 minutes this is recalculated with the real state of charge;
if there is less sun than predicted, the battery charges immediately.

**Required:** PV forecast, PV production sensor and a controllable discharge power.
