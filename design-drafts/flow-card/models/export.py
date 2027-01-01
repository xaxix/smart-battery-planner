"""Write ../images: one base picture per season and light plus a cut-out per device (layers.json: position)."""

import base64
import json
from pathlib import Path

from layers import split

HERE = Path(__file__).parent
OUT = HERE.parent / "images"


def save(name, uri):
    (OUT / name).write_bytes(base64.b64decode(uri.split(",")[1]))
    return name


OUT.mkdir(exist_ok=True)
pictures = {}
for full in sorted((HERE / "full").glob("*.png")):
    names = ["car", "wb", "hp", "bat"] if full.stem.startswith("scene") else ["fbat"]
    base, devices, _, _ = split(full, HERE / "base" / full.name, names)
    pictures[full.stem] = {
        "base": save(f"{full.stem}.webp", base),
        "devices": {k: [save(f"{full.stem}-{k}.webp", v[0]), *v[1:]] for k, v in devices.items()},
    }
anchors = {
    view: json.loads((HERE / "full" / f"{model}-summer-sun.png.json").read_text())
    for view, model in (("house", "scene"), ("flat", "flat"))
}
(OUT / "layers.json").write_text(json.dumps({"anchors": anchors, "pictures": pictures}, indent=1) + "\n")
