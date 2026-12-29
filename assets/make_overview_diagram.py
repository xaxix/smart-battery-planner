"""Generate the overview diagram (German and English).

Run from the assets directory: python3 make_overview_diagram.py
"""

from html import escape

WIDTH = 1100
TOP = 112
CARD_H = 70
CARD_STEP = 84
CORE_X = 400

BLUE = "#1e88e5"
ORANGE = "#f57c00"
PURPLE = "#7e57c2"
GREEN = "#43a047"
TEAL = "#00897b"
GREY = "#78909c"
INDIGO = "#3949ab"

STYLE = """
      .title { font-size: 26px; font-weight: 700; fill: #1f2d3a; }
      .subtitle { font-size: 15px; fill: #5f6b76; }
      .colhead { font-size: 13px; font-weight: 700; fill: #78909c; letter-spacing: 1.2px; }
      .card { fill: #ffffff; stroke: #dfe5ea; stroke-width: 1.2; }
      .ctitle { font-size: 17px; font-weight: 700; fill: #1f2d3a; }
      .ctext { font-size: 13.5px; fill: #5f6b76; }
      .core { fill: #f2f7fd; stroke: #1e88e5; stroke-width: 2; }
      .num { font-size: 15px; font-weight: 700; fill: #ffffff; }
      .foot { font-size: 13px; fill: #1e88e5; font-weight: 600; }
      .flow { stroke: #90a4ae; stroke-width: 2; fill: none; }
      .loop { stroke: #1e88e5; stroke-width: 2; stroke-dasharray: 7 6; fill: none; }
      .looptext { font-size: 14px; fill: #1e88e5; font-weight: 600; }
"""

TEXT = {
    "de": {
        "file": "overview.svg",
        "label": "Smart Battery Planner: Eingänge, Planung und Ergebnisse",
        "title": "Smart Battery Planner – so funktioniert’s",
        "subtitle": "Herstellerneutral: nutzt nur Sensoren und Schalter, die es in Home Assistant schon gibt",
        "heads": [
            "WAS HOME ASSISTANT SCHON WEISS",
            "WAS DER PLANER DARAUS MACHT",
            "WAS DU BEKOMMST",
        ],
        "inputs": [
            (BLUE, "Strompreise", "Tibber, Nord Pool, EPEX Spot … (15 min)"),
            (ORANGE, "PV-Prognose", "Forecast.Solar, Solcast, Open-Meteo"),
            (PURPLE, "Stromzähler", "Netzleistung, z. B. Shelly 3EM"),
            (GREEN, "Batterie", "Ladestand & Energiezähler – jede Marke"),
            (TEAL, "Wechselrichter & PV", "Ausgangsleistung, PV-Erzeugung"),
            (INDIGO, "Haushaltsgeräte", "optional, z. B. Miele, Home Connect"),
        ],
        "steps": [
            ("Verbrauch lernen", ["Haus: pro Wochentag und Stunde", "Geräte: je Programm"]),
            (
                "Plan berechnen",
                ["günstigster Mix aus Laden, Halten,", "Entladen – bis 48 h, inkl. Verlusten"],
            ),
            ("Regeln anwenden", ["Preisschwellen, negative Preise,", "netzdienliches PV-Laden"]),
            (
                "Gerätestart finden",
                ["günstigste Zeit aus Strompreis,", "Sonne und Batterie zusammen"],
            ),
            ("Ladestand absichern", ["zweiter Sensor und Schätzung", "bei Verbindungsabbruch"]),
        ],
        "foot": "neu geplant alle 5 Minuten",
        "outputs": [
            (BLUE, "Automatische Steuerung", "Schalter, Leistung, Modus – jede Batterie"),
            (INDIGO, "Geräte starten günstig", "Waschen, Trocknen, Spülen mit Vorlage"),
            (GREEN, "Ersparnis in Euro", "getrennt nach günstigem Laden und PV"),
            (PURPLE, "Echter Wirkungsgrad", "automatisch aus den Messwerten"),
            (ORANGE, "Seitenleiste & Karten", "Plan, Verlauf, Diagnose, Energiefluss"),
            (GREY, "Sensoren für Automationen", "Aktion, Ziel-Ladestand, Schwellenpreis"),
        ],
        "loop": "Messwerte fließen zurück: Verbrauch und Wirkungsgrad werden laufend nachgelernt",
    },
    "en": {
        "file": "overview-en.svg",
        "label": "Smart Battery Planner: inputs, planning and results",
        "title": "Smart Battery Planner – how it works",
        "subtitle": "Brand neutral: uses only sensors and switches that already exist in Home Assistant",
        "heads": [
            "WHAT HOME ASSISTANT ALREADY KNOWS",
            "WHAT THE PLANNER DOES WITH IT",
            "WHAT YOU GET",
        ],
        "inputs": [
            (BLUE, "Electricity prices", "Tibber, Nord Pool, EPEX Spot … (15 min)"),
            (ORANGE, "PV forecast", "Forecast.Solar, Solcast, Open-Meteo"),
            (PURPLE, "Grid meter", "Grid power, e.g. Shelly 3EM"),
            (GREEN, "Battery", "State of charge & energy – any brand"),
            (TEAL, "Inverter & PV", "Output power, PV production"),
            (INDIGO, "Household appliances", "optional, e.g. Miele, Home Connect"),
        ],
        "steps": [
            ("Learn consumption", ["home: per weekday and hour", "appliances: per program"]),
            (
                "Compute the plan",
                ["cheapest mix of charge, hold and", "discharge – up to 48 h, incl. losses"],
            ),
            ("Apply rules", ["price thresholds, negative prices,", "grid-friendly PV charging"]),
            (
                "Find the best start",
                ["cheapest time for appliances from", "prices, sun and battery together"],
            ),
            (
                "Secure the state of charge",
                ["second sensor and estimate", "when the connection drops"],
            ),
        ],
        "foot": "re-planned every 5 minutes",
        "outputs": [
            (BLUE, "Automatic control", "switches, power, mode – any battery"),
            (INDIGO, "Appliances start cheaply", "washing, drying, dishes via blueprint"),
            (GREEN, "Savings in your currency", "split into cheap charging and PV"),
            (PURPLE, "Real efficiency", "measured automatically"),
            (ORANGE, "Sidebar page & cards", "plan, history, diagnosis, energy flow"),
            (GREY, "Sensors for automations", "action, target SoC, break-even price"),
        ],
        "loop": "Measurements flow back: consumption and efficiency are continuously re-learned",
    },
}


def _text(x: float, y: float, css: str, text: str, *, middle: bool = False) -> str:
    anchor = ' text-anchor="middle"' if middle else ""
    return f'  <text x="{x}" y="{y}"{anchor} class="{css}">{escape(text)}</text>'


def _marker(name: str, color: str) -> str:
    return (
        f'    <marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" '
        f'markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
    )


def _cards(x: int, cards: list[tuple[str, str, str]]) -> list[str]:
    out = []
    for i, (color, title, text) in enumerate(cards):
        y = TOP + i * CARD_STEP
        out += [
            f'  <rect x="{x}" y="{y}" width="300" height="{CARD_H}" rx="12" class="card"/>',
            f'  <rect x="{x}" y="{y}" width="7" height="{CARD_H}" rx="3" fill="{color}"/>',
            _text(x + 22, y + 29, "ctitle", title),
            _text(x + 22, y + 52, "ctext", text),
        ]
    return out


def _arrows(count: int, core_h: int) -> list[str]:
    """Curves between the cards and the core, bundled towards its middle."""
    out = []
    middle = TOP + core_h / 2
    for i in range(count):
        card = TOP + i * CARD_STEP + CARD_H / 2
        core = middle + (card - middle) * 0.7
        for x1, y1, x2, y2 in ((330, card, 398, core), (702, core, 768, card)):
            bend = (x1 + x2) / 2
            path = f"M{x1},{y1:g} C{bend:g},{y1:g} {bend:g},{y2:g} {x2},{y2:g}"
            out.append(f'  <path d="{path}" class="flow" marker-end="url(#arrow)"/>')
    return out


def _core(steps: list[tuple[str, list[str]]], foot: str, core_h: int) -> list[str]:
    out = [f'  <rect x="{CORE_X}" y="{TOP}" width="300" height="{core_h}" rx="16" class="core"/>']
    for i, (title, lines) in enumerate(steps):
        y = TOP + 34 + i * 87
        out += [
            f'  <circle cx="{CORE_X + 28}" cy="{y}" r="14" fill="{BLUE}"/>',
            _text(CORE_X + 28, y + 5, "num", str(i + 1), middle=True),
            _text(CORE_X + 52, y - 2, "ctitle", title),
        ]
        out += [_text(CORE_X + 52, y + 19 + 18 * n, "ctext", line) for n, line in enumerate(lines)]
    bottom = TOP + core_h
    out.append(
        f'  <line x1="420" y1="{bottom - 42}" x2="680" y2="{bottom - 42}" stroke="#cfe0f3"/>'
    )
    out.append(_text(WIDTH / 2, bottom - 16, "foot", foot, middle=True))
    return out


def build(text: dict) -> str:
    count = len(text["inputs"])
    core_h = (count - 1) * CARD_STEP + CARD_H
    bottom = TOP + core_h
    height = bottom + 92
    loop = (
        f"M920,{bottom + 2} L920,{bottom + 30} Q920,{bottom + 42} 908,{bottom + 42} "
        f"L192,{bottom + 42} Q180,{bottom + 42} 180,{bottom + 30} L180,{bottom + 4}"
    )
    font = "Segoe UI, Roboto, Helvetica, Arial, sans-serif"
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
            f'height="{height}" font-family="{font}" role="img" aria-label="{escape(text["label"])}">',
            "  <defs>",
            _marker("arrow", "#90a4ae"),
            _marker("arrowBlue", BLUE),
            f"    <style>{STYLE}    </style>",
            "  </defs>",
            f'  <rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="18" fill="#fafcfe" '
            'stroke="#e3e8ee"/>',
            _text(WIDTH / 2, 44, "title", text["title"], middle=True),
            _text(WIDTH / 2, 70, "subtitle", text["subtitle"], middle=True),
            *[
                _text(x, 100, "colhead", h, middle=True)
                for x, h in zip((180, 550, 920), text["heads"], strict=True)
            ],
            *_cards(30, text["inputs"]),
            *_arrows(count, core_h),
            *_core(text["steps"], text["foot"], core_h),
            *_cards(770, text["outputs"]),
            f'  <path d="{loop}" class="loop" marker-end="url(#arrowBlue)"/>',
            _text(WIDTH / 2, bottom + 70, "looptext", text["loop"], middle=True),
            "</svg>",
            "",
        ]
    )


if __name__ == "__main__":
    for content in TEXT.values():
        with open(content["file"], "w", encoding="utf-8") as handle:
            handle.write(build(content))
