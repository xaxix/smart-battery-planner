"""Put page.html, card.js and the pictures together into one clickable file: draft.html."""

import base64
import json
from pathlib import Path

HERE = Path(__file__).parent


def uri(name):
    return "data:image/webp;base64," + base64.b64encode((HERE / "images" / name).read_bytes()).decode()


data = json.loads((HERE / "images" / "layers.json").read_text())
img = {k: uri(v["base"]) for k, v in data["pictures"].items()}
lay = {k: {d: [uri(x[0]), *x[1:]] for d, x in v["devices"].items()} for k, v in data["pictures"].items()}
head = f"const IMG={json.dumps(img)},LAY={json.dumps(lay)},A={json.dumps(data['anchors'])};\n"
page = (HERE / "page.html").read_text()
(HERE / "draft.html").write_text(page.replace("/*CARD*/", head + (HERE / "card.js").read_text()))
