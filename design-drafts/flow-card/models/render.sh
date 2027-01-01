#!/usr/bin/env bash
# Renders every picture twice (with and without devices) and cuts out the devices.
# Needs: pip install bpy==5.3.1 pillow (Python 3.13). About 20 minutes on 4 cores.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p full base
for light in sun night dawn overcast; do for season in summer winter spring autumn; do for model in scene flat; do
  name="$model-$season-$light"; devices=bat; [ "$model" = scene ] && devices=wb,bat,hp,car
  [ -s "full/$name.png" ] || python "$model.py" "$season" "$light" "$PWD/full/$name.png" 1200 40
  [ -s "base/$name.png" ] || NO="$devices" python "$model.py" "$season" "$light" "$PWD/base/$name.png" 1200 40
done; done; done
python export.py
