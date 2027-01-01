# Drafts: designs for the energy flow card

Working files for [#11](https://github.com/xaxix/smart-battery-planner/issues/11). Not part of the integration, all
values are examples.

- `models/`: the 3D models (Blender as a Python package). `render.sh` renders them and writes `images/`
- `models/blend/`: the same models as Blender files (Blender 5.3). Wallbox, car, heat pump and battery are collections of
  their own. Recreate one with `python scene.py summer sun "$PWD/blend/house.blend" 1200 40` (`flat.py` for the flat)
- `images/`: one picture per building, season and light, plus a transparent cut-out per device. `layers.json` holds the
  positions of the cut-outs and labels as a share of the picture width and height
- `card.js`, `page.html`: the draft. `python build.py` writes `draft.html`, which opens in any browser
- `checks/`: click through all switches (Playwright): `node checks/switches.js`, `node checks/designs.js`

All pictures are rendered from these models, no third-party images are used.
