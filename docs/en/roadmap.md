# Roadmap

**English** · [Deutsch](../de/roadmap.md) · [Back to the start page](../../README.md)

This page shows what comes next for the Smart Battery Planner. The list follows user feedback and can change. There
are no fixed dates. What is already finished is in the [changelog](../../CHANGELOG.md) (in German). *Details* leads to
the exact description on GitHub, where you can also join the discussion.

## Version 2.1 – planned

- **Limit the grid import:** charging the car and the battery at the same time can put a heavy load on your grid
  connection. You will be able to set an optional limit, for example 7 kW. If your home draws more from the grid, the
  planner charges the battery more slowly or pauses it. It only slows down the battery, not the car or other devices.
  If those alone use more than the limit, it will still be exceeded, so this does not replace the fuses in your home.
  Without an EV charger (wallbox) or other large consumers you usually do not need the limit.

  If you like, you will also be able to set a limit for each phase. In many homes the electricity arrives through three
  lines, the phases. Each one supplies some of the devices. If the car and the battery are on the same phase, it can be
  overloaded while the home as a whole is still below its limit. In that case, too, the planner charges the battery more
  slowly or pauses it. For this, your grid meter has to provide a separate value for each phase in Home Assistant.
  Without these limits, only the one for the whole home applies.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/1)

- **Short report for questions in the forum:** if something does not work, you will be able to copy a short overview
  with one button and paste it into your post. It contains the version, the kind of system you have and current
  warnings, but no names of your sensors and devices. For difficult cases the detailed [diagnostics
  file](sidebar.md#diagnosis) remains available. [Details](https://github.com/xaxix/smart-battery-planner/issues/2)

- **See what holding costs:** while the battery holds, it supplies nothing and saves its energy for later. That is not
  entirely free, because the battery and the inverter use a few watts themselves. You will see how much this adds up to:
  in percent of charge, in kWh and in money. If a battery holds for a whole day, its charge may drop by about 4 %, for
  example. Yours may lose more or less. The loss will be shown under [History & plan](sidebar.md#history--plan) for every
  planned hold, per month in the [balance](sidebar.md#balance) and per day in the [diagnosis](sidebar.md#diagnosis). It
  is already deducted from the savings in the balance today, so you do not need to subtract it yourself.

  Because more values will be added to the balance, you will be able to expand and collapse the box “What does the battery
  save you?” there. When collapsed, it still shows how much you have saved.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/6)

- **Balance by year:** so far, the [balance](sidebar.md#balance) shows at most the last 12 months. In future, all months
  will be kept, and every year gets its own total, for example for savings and charged energy. Past years are collapsed:
  you only see their total. Click a year to see its individual months. The total of all years is at the bottom.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/7)

## Version 2.2 – planned

- **See at a glance which devices are using electricity:** the [energy flow](cards.md#energy-flow-card) card shows on
  the dashboard how electricity flows between solar panels, battery, grid and house. In the future you will also be
  able to show the heat pump, the wallbox (charging station for the car) and household appliances there as small
  circles of their own. The house then only shows what all other devices use together. Example: your house uses 2,500
  W, 2,000 W of it for the heat pump. The card then shows 2,000 W at the heat pump and 500 W at the house.
  Requirement: Home Assistant knows the current consumption of the device, for example from a smart plug that measures
  power. You choose whether the devices are always visible or only while they use electricity. You will also be able to show
  how much solar power is expected today and tomorrow. All of this is switched off at first, so your card stays as it
  is. [Details](https://github.com/xaxix/smart-battery-planner/issues/10)

- **Choose the look of the energy flow card:** the card shows where your electricity is coming from and where it is
  going right now. In the future you will be able to choose between six designs in the settings of the card: the card
  as it is today, large numbers with little text for a tablet on the wall, a dark view with glowing lines, simple tiles,
  a list and a photorealistic *House view*. The values are the same in every design, only the presentation changes. If you do
  not change anything, your card stays as it is.

  For the *House view* you choose a house or a flat with a balcony. The picture shows the current values of grid, solar
  panels, home and battery, with devices such as a wallbox or heat pump below it. The picture changes by itself with the
  season and time of day and, if you like, with the weather, for example snow, rain or fog. For this the card uses the
  weather forecast from Home Assistant. Without it, the picture only follows the season and time of day.

  Do you have an idea for a design of your own? You will be able to submit it on GitHub, the project page on the
  internet. You adapt a template, for example its colors and layout, and do not need any programming. Here are the
  [instructions](designs.md). [Details](https://github.com/xaxix/smart-battery-planner/issues/11)

- **More languages:** so far the interface is available in German and English. In the future, anyone will be able to
  contribute a translation, for example Dutch or French. You will only have to translate the English texts and submit
  them on GitHub, without any programming. You need a free account there. Texts that are not translated yet appear in
  English. The instructions will follow when it is ready. [Details](https://github.com/xaxix/smart-battery-planner/issues/3)

- **Is the planning worth it? More comparisons on the Balance page:** the [Balance](sidebar.md#balance) page in the
  sidebar already shows what you save compared with a house without a battery. Next to it are two simpler batteries for
  comparison: one that only stores solar power, and one that charges at the cheapest hours with a simple timer. Two
  comparisons are to be added:
  - What would you have saved if the battery had been charged to a fixed level every night, for example to 70 % or
    100 %?
  - You can also let the planner only give recommendations, without controlling the battery. What would you have saved
    if it had controlled the battery?

  [Details](https://github.com/xaxix/smart-battery-planner/issues/5)

- **Changing feed-in compensation:** you are paid for solar power that you do not use and feed into the grid. So far you
  enter a fixed amount per kWh for this. With some contracts it changes during the day. In the future you will be able
  to select a sensor from Home Assistant that knows the changing amounts instead, for example from the integration of
  your electricity supplier. The planner then knows when feeding in pays off and when it is better to store the solar
  power in the battery. The savings and the [Balance](sidebar.md#balance) page will use it, too. If you are paid a fixed
  amount for feeding in, nothing changes for you, even if you buy electricity at a dynamic price.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/8)

- **Charge the car without overloading the grid connection:** from version 2.1 on, you can set how much power your home
  should draw from the grid at most (see *Limit the grid import* above). However, this limit only slows down the battery,
  not the car. In the future, a sensor will show how much power is still free below the limit. Example: your limit is
  7 kW, your home is drawing 4 kW and the battery is not charging. The sensor then shows 3 kW. If there is not enough
  power for both, the car comes first: the planner charges the battery more slowly or pauses it.

  The planner does not control the car itself, it only provides the value for it. With it you can build an automation of
  your own in Home Assistant, i.e. a routine that charges the car faster or more slowly. Requirement: Home Assistant can
  adjust the charging power of your EV charger (wallbox).
  [Details](https://github.com/xaxix/smart-battery-planner/issues/12)

## Version 2.3 – planned

- **Set up other popular cards with ease:** many people use the cards *Power Flow Card Plus* (power right now) or
  *Energy Flow Card Plus* (energy of a period, for example today) in their dashboard. So far you have to find every
  sensor for them yourself. In the future you copy a ready-made text from the sidebar that already contains your sensors
  and paste it into the dashboard. The cards are made by the developer flixlix and are not part of the battery planner;
  you install them yourself through HACS first. [Details](https://github.com/xaxix/smart-battery-planner/issues/14)

- **Values right at the heat pump and wallbox:** the design *House view* of the [energy flow](cards.md#energy-flow-card)
  card shows both devices in the picture, but their consumption is shown below it. In the future it is shown right at the
  device, as with grid, solar panels, home and battery. [Details](https://github.com/xaxix/smart-battery-planner/issues/15)

## Under review

In the future, new ways of forecasting and planning will first run silently: the planner calculates them on the side
and compares them with what really happened. This does not change anything for your battery. A new way is only
switched on once it has proven to be better.

- **Reserve for cloudy days:** the forecast for solar power is sometimes wrong. The planner compares many options for
  when and how much to charge. If two cost almost the same, it could choose the one that leaves more energy in the
  battery, in case there is less sun than expected. It is planned to run silently from version 2.1 on.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/4)

## Your idea

Post it in the
[forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
or open an [issue](https://github.com/xaxix/smart-battery-planner/issues) on GitHub. A short description of your system
and what you are missing helps most.
