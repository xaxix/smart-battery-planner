"""Generate the "typical installation" diagram (German and English).

Run from the assets directory: python3 make_setup_diagram.py
"""

from html import escape

WIDTH = 1270
RIGHT_X = 570
RIGHT_W = 670
COL_VALUE = RIGHT_X + 48
COL_FIELD = RIGHT_X + 190
COL_SECTION = RIGHT_X + RIGHT_W - 16
CARD_HEAD = 46
LINE_H = 22
CARD_GAP = 10

COLORS = {
    1: "#7e57c2",
    2: "#1e88e5",
    3: "#00897b",
    4: "#43a047",
    5: "#fb8c00",
    6: "#3949ab",
    7: "#f9a825",
}

TEXT = {
    "de": {
        "file": "setup.svg",
        "title": "Typische Installation – wo trage ich was ein?",
        "subtitle": "Beispiel: Balkonkraftwerk mit Batterie und Mess-Steckdosen. "
        "Die Nummern zeigen, welches Gerät welche Felder füllt.",
        "left": "DEINE INSTALLATION",
        "right": "WO DU ES IM BATTERIEPLANER EINTRÄGST",
        "integrations": "aus Integrationen",
        "grid": "Stromnetz",
        "bus": "Hausverteilung",
        "house": "Haushalt",
        "dc": "Gleichstrom",
        "pv": "PV-Module",
        "charge": "laden",
        "supply": "abgeben",
        "short": {2: ("Mess-Steckdose", "vor der Batterie"), 3: ("Mess-Steckdose", "am Wechselrichter")},
        "foot": "Tipp: Nötig sind nur 4 (Ladestand) und 6 (Strompreis) – "
        "jedes weitere Gerät macht Plan und Auswertung genauer.",
        "aria": "Typische Installation: welche Geräte welche Felder der Integration füllen",
        "devices": [
            (1, "Hauptzähler", "z. B. Shelly 3EM, Tibber Pulse",
             [("Messwert (W)", "Netzleistung", "Geräte › Stromzähler")]),
            (2, "Mess-Steckdose vor der Batterie", "z. B. Shelly Plug",
             [("Schalter", "Schalter Netzladen", "Geräte › Batterie"),
              ("Messwert (W)", "AC-Ladeleistung der Batterie", "Geräte › Batterie"),
              ("Energie (kWh)", "Aus dem Netz geladene Energie", "Geräte › Batterie › Erweitert")]),
            (3, "Mess-Steckdose am Wechselrichter", "z. B. Shelly Plug",
             [("Messwert (W)", "Wechselrichter-Ausgangsleistung", "Geräte › Wechselrichter")]),
            (4, "Batterie", "z. B. EcoFlow Delta",
             [("Ladestand (%)", "Batterie-Ladestand", "Geräte › Batterie"),
              ("Energiezähler", "Batterie geladene / entladene Energie", "Geräte › Batterie › Erweitert"),
              ("Regler Laden (W)", "Ladeleistung Netzladen", "Geräte › Batterie")]),
            (5, "Wechselrichter", "z. B. EcoFlow PowerStream",
             [("PV-Messwert (W)", "PV-Erzeugung", "Geräte › PV-Anlage"),
              ("Regler Abgabe (W)", "Entladeleistung", "Geräte › Wechselrichter"),
              ("Betriebsmodus", "Modus-Auswahl", "Geräte › Wechselrichter"),
              ("Ladestand, Ersatz", "Zweiter Ladestand-Sensor", "Geräte › Batterie › Erweitert")]),
            (6, "Stromtarif", "z. B. Tibber, Nord Pool",
             [("Preisvorschau", "Preisquelle", "Einstellungen › Strompreis")]),
            (7, "PV-Prognose", "z. B. Forecast.Solar, Solcast",
             [("Prognose", "PV-Prognose", "Geräte › PV-Anlage")]),
        ],
    },
    "en": {
        "file": "setup-en.svg",
        "title": "Typical installation – which value goes where?",
        "subtitle": "Example: balcony solar with a battery and smart plugs. "
        "The numbers show which device fills which fields.",
        "left": "YOUR INSTALLATION",
        "right": "WHERE TO ENTER IT IN THE BATTERY PLANNER",
        "integrations": "from integrations",
        "grid": "Grid",
        "bus": "Distribution board",
        "house": "Household",
        "dc": "DC link",
        "pv": "PV panels",
        "charge": "charge",
        "supply": "supply",
        "short": {2: ("Smart plug", "in front of the battery"), 3: ("Smart plug", "at the inverter")},
        "foot": "Tip: only 4 (state of charge) and 6 (prices) are required – "
        "every further device makes plan and evaluation more accurate.",
        "aria": "Typical installation: which devices fill which fields of the integration",
        "devices": [
            (1, "Main meter", "e.g. Shelly 3EM, Tibber Pulse",
             [("Reading (W)", "Grid power", "Devices › Grid meter")]),
            (2, "Smart plug in front of the battery", "e.g. Shelly Plug",
             [("Switch", "Grid charging switch", "Devices › Battery"),
              ("Reading (W)", "Battery AC charging power", "Devices › Battery"),
              ("Energy (kWh)", "Grid charged energy", "Devices › Battery › Advanced")]),
            (3, "Smart plug at the inverter", "e.g. Shelly Plug",
             [("Reading (W)", "Inverter output power", "Devices › Inverter")]),
            (4, "Battery", "e.g. EcoFlow Delta",
             [("SoC (%)", "Battery state of charge", "Devices › Battery"),
              ("Energy counters", "Battery charged / discharged energy", "Devices › Battery › Advanced"),
              ("Charge control (W)", "Grid charging power", "Devices › Battery")]),
            (5, "Inverter", "e.g. EcoFlow PowerStream",
             [("PV reading (W)", "PV production", "Devices › PV system"),
              ("Output control (W)", "Discharge power", "Devices › Inverter"),
              ("Operating mode", "Mode selection", "Devices › Inverter"),
              ("SoC, backup", "Second state of charge sensor", "Devices › Battery › Advanced")]),
            (6, "Electricity tariff", "e.g. Tibber, Nord Pool",
             [("Price forecast", "Price source", "Settings › Electricity price")]),
            (7, "PV forecast", "e.g. Forecast.Solar, Solcast",
             [("Forecast", "PV forecast", "Devices › PV system")]),
        ],
    },
}

STYLE = """
    <style>
      .title { font-size: 26px; font-weight: 700; fill: #1f2d3a; }
      .subtitle { font-size: 14.5px; fill: #5f6b76; }
      .colhead { font-size: 13px; font-weight: 700; fill: #78909c; letter-spacing: 1.2px; }
      .card { fill: #ffffff; stroke: #dfe5ea; stroke-width: 1.2; }
      .dev { font-size: 15px; font-weight: 700; fill: #1f2d3a; }
      .ex { font-size: 12px; fill: #78909c; }
      .num { font-size: 14px; font-weight: 700; fill: #ffffff; }
      .val { font-size: 13px; fill: #5f6b76; }
      .field { font-size: 13px; font-weight: 600; fill: #1f2d3a; }
      .sec { font-size: 12px; fill: #1e88e5; font-weight: 600; }
      .lbl { font-size: 12px; fill: #78909c; }
      .wire { stroke: #90a4ae; stroke-width: 2.5; fill: none; }
      .bus { stroke: #607d8b; stroke-width: 5; stroke-linecap: round; }
      .dc { stroke: #43a047; stroke-width: 2.5; stroke-dasharray: 6 5; fill: none; }
      .foot { font-size: 13.5px; fill: #1e88e5; font-weight: 600; }
    </style>"""

DEFS = """
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"
            orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#90a4ae"/></marker>"""


def _t(x, y, text, cls, anchor="start"):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(text)}</text>'


def _badge(x, y, number):
    return (
        f'<circle cx="{x}" cy="{y}" r="13" fill="{COLORS[number]}"/>'
        + _t(x, y + 5, str(number), "num", "middle")
    )


def _box(x, y, w, h, number, title, example=None):
    """A device in the schematic: card with colored edge, badge and labels."""
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="card"/>',
        f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{COLORS.get(number, "#b0bec5")}"/>',
    ]
    text_x = x + 18
    if number:
        parts.append(_badge(x + 30, y + h / 2, number))
        text_x = x + 52
    title_y = y + (h / 2 - 3 if example else h / 2 + 5)
    parts.append(_t(text_x, title_y, title, "dev"))
    if example:
        parts.append(_t(text_x, title_y + 18, example, "ex"))
    return parts


def _schematic(tr, devices):
    """Left side: how the devices are wired."""
    names = {number: (title, example) for number, title, example, _ in devices}
    names.update(tr["short"])
    p = [_t(285, 112, tr["left"], "colhead", "middle"), _t(40, 146, tr["integrations"], "lbl")]
    p += _box(40, 156, 225, 62, 6, *names[6])
    p += _box(285, 156, 245, 62, 7, *names[7])
    p += _box(40, 262, 130, 50, 0, tr["grid"])
    p += _box(230, 254, 300, 66, 1, *names[1])
    p.append('<path d="M170,287 L228,287" class="wire" marker-end="url(#arr)"/>')
    p.append('<path d="M380,320 L380,382" class="wire"/>')
    p.append('<line x1="60" y1="384" x2="520" y2="384" class="bus"/>')
    p.append(_t(60, 372, tr["bus"], "lbl"))
    # Battery branch (charging from the socket).
    p.append('<path d="M130,386 L130,428" class="wire" marker-end="url(#arr)"/>')
    p += _box(40, 430, 220, 78, 2, *names[2])
    p.append('<path d="M130,508 L130,560" class="wire" marker-end="url(#arr)"/>')
    p.append(_t(140, 540, tr["charge"], "lbl"))
    p += _box(40, 562, 220, 66, 4, *names[4])
    # Inverter branch (supplying the house).
    p.append('<path d="M390,428 L390,388" class="wire" marker-end="url(#arr)"/>')
    p += _box(300, 430, 230, 78, 3, *names[3])
    p.append('<path d="M390,560 L390,510" class="wire" marker-end="url(#arr)"/>')
    p.append(_t(400, 540, tr["supply"], "lbl"))
    p += _box(300, 562, 230, 66, 5, *names[5])
    # DC link and PV panels.
    p.append('<path d="M260,595 L300,595" class="dc"/>')
    p.append(_t(280, 652, tr["dc"], "lbl", "middle"))
    p += _box(330, 690, 170, 50, 0, tr["pv"])
    p.append('<path d="M415,690 L415,630" class="wire" marker-end="url(#arr)"/>')
    p.append('<path d="M280,386 L280,410" class="wire" marker-end="url(#arr)"/>')
    p.append(_t(280, 424, tr["house"], "lbl", "middle"))
    return p


def _card(y, number, title, example, rows):
    """Right side: one device with its values and target fields."""
    h = CARD_HEAD + LINE_H * len(rows) + 8
    p = [
        f'<rect x="{RIGHT_X}" y="{y}" width="{RIGHT_W}" height="{h}" rx="12" class="card"/>',
        f'<rect x="{RIGHT_X}" y="{y}" width="6" height="{h}" rx="3" fill="{COLORS[number]}"/>',
        _badge(RIGHT_X + 30, y + 24, number),
        _t(COL_VALUE, y + 29, title, "dev"),
        _t(COL_SECTION, y + 29, example, "ex", "end"),
    ]
    for i, (value, field, section) in enumerate(rows):
        row_y = y + CARD_HEAD + 12 + i * LINE_H
        p += [
            _t(COL_VALUE, row_y, value, "val"),
            _t(COL_FIELD - 14, row_y, "→", "val"),
            _t(COL_FIELD, row_y, field, "field"),
            _t(COL_SECTION, row_y, section, "sec", "end"),
        ]
    return p, h


def build(lang):
    """Return the SVG document for one language."""
    tr = TEXT[lang]
    body = [_t(RIGHT_X + RIGHT_W / 2, 112, tr["right"], "colhead", "middle")]
    y = 126
    for device in tr["devices"]:
        parts, h = _card(y, *device)
        body += parts
        y += h + CARD_GAP
    height = y + 56
    body += _schematic(tr, tr["devices"])
    body.append(_t(WIDTH / 2, height - 24, tr["foot"], "foot", "middle"))
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
        f'height="{height}" font-family="Segoe UI, Roboto, Helvetica, Arial, sans-serif" '
        f'role="img" aria-label="{escape(tr["aria"])}">',
        DEFS + STYLE + "\n  </defs>",
        f'<rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="18" fill="#fafcfe" '
        'stroke="#e3e8ee"/>',
        _t(WIDTH / 2, 44, tr["title"], "title", "middle"),
        _t(WIDTH / 2, 70, tr["subtitle"], "subtitle", "middle"),
    ]
    return "\n  ".join(head + body) + "\n</svg>\n"


if __name__ == "__main__":
    for language, texts in TEXT.items():
        with open(texts["file"], "w", encoding="utf-8") as handle:
            handle.write(build(language))
