# Your own designs for the energy flow card

**English** · [Deutsch](../de/designs.md) · [Back to the start page](../../README.md)

The energy flow card shows where your electricity is coming from and where it is going right now. If you do not like any
of the [ready-made designs](cards.md#choose-a-design), you can create your own and, if you like, contribute it for everyone.

You do not have to program. A design is a text file that says what is where in the picture. A little patience for trying
things out helps. The card always calculates the values, you only decide what it looks like.

![Example "My list": on a dark background sun, battery, grid and house below each other, each with its symbol on the left and its value on the right](../../assets/design-example-en.png)

## How to try it out

> **Did you already save a design of your own in the test version 2.2.0b2? Then save a copy before you update.** There the
> folder was still in `custom_components` → `smart_battery_planner` → `frontend` → `designs`, and every update empties it.
> Open your file in the *File editor*, copy the whole text and save it on your computer. After the update and the restart,
> create the file again in the new folder with step 3.

1. Copy the [example below](#a-complete-example): move the mouse over it and click the symbol with the two sheets on the
   right.
2. Open an editor for files in Home Assistant, for example *File editor*. If you do not have it, go to *Settings → Apps*
   (formerly *Add-ons*), search the store for *File editor*, install and start it. If you do not have this menu item, you
   need access to the folder in which Home Assistant keeps its files. Ask the person who set it up, or ask in the
   [forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372).
3. In the *File editor*, click the folder symbol at the top left and then, one after the other, `smart_battery_planner`
   and `designs`. This is the folder in the first list, not the one with the same name in
   `custom_components`. The battery planner creates it itself from version 2.2.0b3 on. If you do not see it after the update,
   restart Home Assistant. Create a new file there, for example `my-list.json`. The name
   consists of lower case letters, digits and hyphens and ends with `.json`. Paste the example and save it with the disk
   symbol at the top right.
4. Reload your dashboard in the browser. Select the pencil at the top right, then *Edit* on the energy flow card. Under
   **Design** you now find *My list*.
5. Change something. For example, replace the value `#1f2937` in the line `background` with `#14532d`, save and reload the
   dashboard: the background is now dark green. You find such color codes on the internet under “color picker”: click a
   color and copy the code including the `#`.

Your file stays with every update of the battery planner. It is also part of the backups of Home Assistant, as long as you
include the settings there. If it has the same name as one of our designs, for example `tablet.json`, the card shows your
version.

### If something is wrong

The card then shows the *Standard* design and the reason above it. In the list of designs there is a ⚠ before the name. The
most common messages:

| Message | What to do |
|---|---|
| `line 12: Expecting ',' delimiter` | A comma is missing in line 12 or at the end of the line before |
| `element 3, x: has to be a number without quotation marks` | In the third entry under `elements`, the number after `x` is in quotation marks. Remove them. Everything in curly brackets counts as one entry, empty lines do not count |
| `element 3, colour: is not known here` | This setting does not exist, often it is a typing error |
| `element 3: lies outside the picture` | The entry goes beyond the edge. Change `x`, `y` or the size |
| `the value grid.power is missing` | A [value that every design has to show](#the-available-values) is missing |

## A complete example

This is how the picture above is made. The card already includes this design as *List*. You only need
the line `author` if you contribute your design, otherwise delete it:

```json
{
  "name": {"en": "My list", "de": "Meine Liste"},
  "author": "your-github-name",
  "width": 360,
  "height": 210,
  "background": "#1f2937",
  "colors": {"text": "#ffffff"},
  "devices": {"x": 12, "y": 214, "width": 336},
  "elements": [
    {"type": "icon", "icon": "pv", "x": 36, "y": 30, "color": "pv", "scale": 1.3},
    {"type": "text", "text": {"en": "Sun", "de": "Sonne"}, "x": 64, "y": 36, "size": 16, "align": "left", "show": "pv"},
    {"type": "value", "value": "pv.power", "x": 340, "y": 36, "size": 18, "align": "right", "weight": "bold"},

    {"type": "icon", "icon": "battery", "x": 36, "y": 80, "color": "battery", "scale": 1.3},
    {"type": "value", "value": "battery.short", "x": 64, "y": 86, "size": 16, "align": "left"},
    {"type": "value", "value": "battery.soc", "x": 340, "y": 86, "size": 18, "align": "right", "weight": "bold"},

    {"type": "icon", "icon": "grid", "x": 36, "y": 130, "color": "grid", "scale": 1.3},
    {"type": "value", "value": "grid.name", "x": 64, "y": 136, "size": 16, "align": "left"},
    {"type": "value", "value": "grid.state", "x": 120, "y": 136, "size": 12, "align": "left", "opacity": 0.7},
    {"type": "value", "value": "grid.power", "x": 340, "y": 136, "size": 18, "align": "right", "weight": "bold"},

    {"type": "line", "points": [[20, 156], [340, 156]], "width": 1, "opacity": 0.3},

    {"type": "icon", "icon": "house", "x": 36, "y": 182, "scale": 1.3},
    {"type": "value", "value": "house.name", "x": 64, "y": 188, "size": 16, "align": "left"},
    {"type": "value", "value": "house.power", "x": 340, "y": 188, "size": 18, "align": "right", "weight": "bold"}
  ]
}
```

## Our designs as templates

You do not have to start from scratch. The ready-made designs of the card are also available as files that you can adapt:

![The templates Circles, Circles at night, Plain tiles, Tablet and My house](../../assets/design-examples-en.png)

| Template | Based on the design | What it shows you |
|---|---|---|
| [circles.json](../design-examples/circles.json) | *Standard*, without the sky | circles, curved lines with travelling dots, the colored ring around the house |
| [circles-night.json](../design-examples/circles-night.json) | *Dark* | the same with a dark background and its own colors |
| [tiles.json](../design-examples/tiles.json) | *Simple* | tiles with round corners |
| [tablet.json](../../custom_components/smart_battery_planner/frontend/designs/tablet.json) | *Tablet*, the original | large numbers, texts below the picture hidden |
| [my-house.json](../design-examples/my-house.json) | *House view* as a house | our picture of the house as the background, with its own labels |

Open a template and click the symbol with the two sheets at the top right of the text (*Copy raw file*). Then continue
[above from step 2](#how-to-try-it-out), but paste the template instead of the example. Give the file a name of its own. These are already
taken: `tablet.json`, `standard.json`, `dark.json`, `simple.json`, `list.json` and
`house.json`. Also change the text after `"en"` in the line `name`, for example to `"My design"`. That is
what it is called in the list.

## What the file looks like

Think of the picture as a sheet of paper. `x` counts from left to right, `y` from top to bottom. In the example the sheet
is 360 wide and 210 high. The card enlarges or shrinks it to fit.

Watch out for these details: names and texts are in straight quotation marks, numbers are not. Decimals are written with a
point (`0.5`). There is a comma between two entries, but none after the last one.

**At the top** is what concerns the whole picture:

| Entry | Meaning |
|---|---|
| `name` | Name in the list of designs. English (`en`) is required, German (`de`) and other languages are possible |
| `author` | Your name on GitHub, if you would like to be mentioned. You can also leave out the line |
| `width`, `height` | Width (200 to 1000) and height (100 to 1000) |
| `background` | Color of the background, or `"house"` or `"flat"` for our picture of the house or the flat. It changes with season, time of day and weather. Without this entry you see the color of the card |
| `colors` | Your own colors for `text`, `pv`, `grid`, `battery` and `device` (devices) |
| `details` | `false` leaves out the texts below the picture (origin of the electricity, price, next step) |
| `devices` | Place for devices such as a wallbox or heat pump: top left corner (`x`, `y`) and width. This entry is required. In the example the place begins at 214, just below the sheet that is 210 high. When devices are shown, the picture gets longer at the bottom by itself |

**Under `elements`** is what you see in the picture. Entries further down the list are drawn on top:

| `type` | Draws | Required | Possible |
|---|---|---|---|
| `value` | a current value | `value`, `x`, `y` | `size`, `weight`, `align` |
| `text` | a fixed text | `text`, `x`, `y` | `size`, `weight`, `align` |
| `icon` | a symbol: `pv`, `grid`, `battery` or `house` | `icon`, `x`, `y` (center) | `scale` (2 = twice as large) |
| `rect` | a rectangle | `x`, `y`, `width`, `height` | `radius` (round corners), `border` (border color), `border_width` |
| `circle` | a circle | `x`, `y` (center), `radius` | `border`, `border_width` |
| `line` | a line through several points | `points` | `width` (thickness), `flow`, `curved` |
| `ring` | a ring whose colors show where the house gets its electricity from | `x`, `y` (center), `radius` | `width` (thickness) |

- **Colors:** every entry can have a `color`, as a color code such as `"#1f2937"` (search the internet for “color picker”)
  or as a name: `text`, `pv`, `grid`, `battery`, `device` or `card` (color of the card).
- **Transparency:** `opacity` is a number between `0` (invisible) and `1` (solid). Any value in between works too, for
  example `0.5` for half transparent.
- **Text:** `size` is the font size, `weight` is `normal` or `bold`. With `align` you decide whether the text begins at `x`
  (`left`), ends there (`right`) or has its center there (`center`).
- **Only show what is there:** not everyone has solar panels or a battery. The card then leaves out their values and
  symbols by itself. If a text or shape belongs to them, add `"show": "pv"` or `"show": "battery"`.
- **Curved line:** with `"curved": true` and exactly three points the line becomes a curve. The point in the middle pulls it
  towards itself.
- **Flowing electricity:** if you give a line a `flow`, it only appears while electricity flows there, and dots travel in
  the direction of the flow. The first point of the line belongs to the end named first: `pvHouse` (PV to the house),
  `pvBattery`, `pvGrid`, `gridHouse`, `batteryHouse`, `gridBattery`. Electricity from the battery to the grid travels
  backwards on the line `gridBattery`.

### The available values

Every design has to show the bold ones, even if you do not have a battery yourself, for example. That way it suits everyone:

| Value | Example |
|---|---|
| **`pv.power`**, `pv.name` | “390 W”, “PV” |
| **`grid.power`**, **`grid.state`**, `grid.name` | “600 W”, “import” or “export”, “Grid” |
| **`battery.soc`** (state of charge) or **`battery.power`** | “52 %”, “800 W” |
| **`battery.short`** or **`battery.state`** | “charging 800 W”, “52 % · charging” |
| `battery.name` | “Battery” |
| `flow.pvHouse` and so on, for every name under `flow` | “390 W”, empty while nothing flows there |
| **`house.power`**, `house.name` | “990 W”, “House” |

## Contribute your design

If you like your design, everyone can have it. You cannot break anything: you only send us a suggestion (GitHub
calls it a *pull request*), and we include it if everything is fine. You need a free account at [GitHub](https://github.com/signup), the site
where this project lives.

1. Look at your design on a phone and on a computer, with and without devices. Are all numbers easy to read?
2. Sign in to GitHub and open the [folder with the designs](../../custom_components/smart_battery_planner/frontend/designs).
   Click *Add file → Create new file* at the top right. If GitHub asks whether you want to create your own copy of the project (*Fork this repository*), confirm it.
3. Enter the file name at the top and paste the content of your file into the large field.
4. Click *Commit changes* at the top right, then *Propose changes*, and on the next page *Create pull request*. You can add
   a picture of your design to the text field. Then click *Create pull request* once more.

We then look at the design. An automatic check searches for mistakes. Only what is described on this page is allowed: it
rejects program code, links and pictures from the internet. If something is wrong, the answer is on the same page and we
will help you. Your design is included in the next version.

Do not use names or logos of manufacturers. Everyone may freely use and change the whole project
([MIT license](../../LICENSE)). This then applies to your design as well.
