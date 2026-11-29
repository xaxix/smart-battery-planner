# Smart Battery Planner

[![Validate](https://github.com/xaxix/smart-battery-planner/actions/workflows/validate.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)

Home-Assistant-Integration, die einen Heimspeicher (z. B. am Balkonkraftwerk) **mit dynamischen
Strompreisen, PV-Prognose und gelerntem Verbrauch** plant und steuert – und zeigt, **wie viel du
dadurch sparst** und **wie effizient deine Batterie wirklich ist**.

*English summary below.*

<p align="center"><img src="custom_components/smart_battery_planner/brand/logo.png" alt="Smart Battery Planner" width="400"></p>

## Was sie macht

- **Plant Laden und Entladen** für die nächsten bis zu 48 h (so weit Preise bekannt sind).
  Statt fester Schwellen („günstigste 30 %“) rechnet sie den echten Break-even inklusive
  Lade-/Entladeverlusten und Batterieverschleiß: Geladen wird nur, wenn
  `Preis jetzt ÷ Wirkungsgrad + Verschleiß < Preis, zu dem die Energie später gebraucht wird`.
- **Hält die Batterie zurück** für teure Stunden (z. B. Abendspitze), statt sie mittags leer zu fahren.
- **Berücksichtigt die PV-Prognose** (Forecast.Solar, Solcast, Open-Meteo …): Wenn die Sonne die
  Batterie ohnehin füllt, wird nicht teuer aus dem Netz geladen.
- **Lernt deinen Verbrauch** pro Wochentag und Stunde aus der Home-Assistant-Langzeitstatistik deines
  Stromzählers (Shelly 3EM, Tibber Pulse …).
- **Steuert selbst** – herstellerunabhängig über beliebige `switch`/`number`-Entitäten (EcoFlow,
  Zendure, Anker, Growatt …), optional mit **Nulleinspeisung** (Entladeleistung folgt dem Zähler).
- **Misst den Wirkungsgrad automatisch**: Immer wenn die Batterie wieder den gleichen Ladestand
  erreicht und dazwischen genug Energie geflossen ist, ergibt `entladen ÷ geladen` den echten
  Gesamtwirkungsgrad. Der Median der letzten Messungen fließt (optional) in die Planung ein.
- **Wertet die Ersparnis aus** – getrennt nach *günstigem Netzladen* und *PV* – für heute und gesamt,
  als Langzeitstatistik nutzbar (Monats-/Jahreswerte über die Statistik-Karte).

## Installation (HACS / Marketplace)

1. In Home Assistant **HACS** (ab 2026.11: *Einstellungen → Marketplace*) öffnen.
2. Menü ⋮ → **Benutzerdefinierte Repositories** → `https://github.com/xaxix/smart-battery-planner`,
   Typ **Integration**.
3. „Smart Battery Planner“ installieren und Home Assistant neu starten.
4. *Einstellungen → Geräte & Dienste → Integration hinzufügen → Smart Battery Planner*.

## Einrichtung

Alles läuft über die Oberfläche, jeder Schritt lässt sich später in den Optionen ändern.

| Schritt | Was du angibst |
|---|---|
| **Batterie** | Ladestand-Sensor (%), nutzbare Kapazität, min./max. Ladestand, max. Lade-/Entladeleistung, Wirkungsgrad (Startwert, z. B. 85 %) |
| **Strompreis** | Tibber (offizielle Integration), Nord Pool (Core) oder ein Sensor mit Preisprognose-Attributen (Nord Pool HACS, EPEX Spot, ENTSO-E …). Für reine Börsenpreise: Zusatzkosten + MwSt. Einspeisevergütung, Verschleißkosten |
| **Steuerung** | Schalter fürs Netzladen und/oder Ladeleistung, Schalter fürs Entladen und/oder Entladeleistung. Feste Leistung oder Nulleinspeisung. Leer lassen = nur Empfehlungen |
| **Messung & Prognose** | Netzleistung (Zähler), Wechselrichter-Ausgangsleistung, Energiezähler geladen/entladen (für Ersparnis & Wirkungsgrad), PV-Prognose |

### Beispiel: EcoFlow mit PowerStream (ecoflow_cloud)

- Ladestand: `sensor.<delta/river>_main_battery_level`
- Netzladen: AC-Laden-Schalter bzw. `number.<…>_ac_charging_power`
- Entladeleistung: `number.<powerstream>_custom_load_power` (Modus *Nulleinspeisung* + Shelly 3EM)
- Energiezähler: *Charge/Discharge Energy*-Sensoren der Batterie
- Mindestabstand zwischen Änderungen: 30 s oder mehr (schont die EcoFlow-Cloud)

> **Tipp Wirkungsgrad:** Wähle für geladen/entladen möglichst die **AC-seitigen** Zähler, dann
> enthält der gemessene Wirkungsgrad auch die Wechselrichterverluste.

## Entitäten

| Entität | Bedeutung |
|---|---|
| `select.*_modus` | **Automatisch**, Nur empfehlen, Eigenverbrauch (kein Netzladen), Jetzt laden, Ladung halten |
| `sensor.*_aktion` | Aktuelle Aktion (Laden/Halten/Entladen); Attribut `plan` mit den nächsten Blöcken |
| `binary_sensor.*_aus_netz_laden` / `*_entladen_erlaubt` | Für eigene Automationen |
| `sensor.*_ziel_ladestand` | Geplanter Ladestand am Ende des nächsten Ladeblocks |
| `sensor.*_lade_schwellenpreis` | Bis zu diesem Preis lohnt sich Laden gerade |
| `sensor.*_aktueller_preis`, `*_kosten_gespeicherte_energie` | Preis jetzt / was die Energie im Akku gekostet hat |
| `sensor.*_ersparnis_gesamt`, `*_heute`, `*_durch_gunstiges_laden`, `*_durch_pv` | Auswertung |
| `sensor.*_erwartete_ersparnis_plan` | Was der aktuelle Plan gegenüber „ohne Batterie“ spart |
| `sensor.*_gemessener_wirkungsgrad` | Automatisch gemessen (Attribut `samples`) |
| `sensor.*_verbrauchsprognose_24_h`, `*_pv_prognose_24_h` | Grundlage der Planung |

### Dashboard-Beispiel

```yaml
type: vertical-stack
cards:
  - type: entities
    entities:
      - select.smart_battery_planner_modus
      - sensor.smart_battery_planner_aktion
      - sensor.smart_battery_planner_ziel_ladestand
      - sensor.smart_battery_planner_aktueller_preis
      - sensor.smart_battery_planner_lade_schwellenpreis
      - sensor.smart_battery_planner_gemessener_wirkungsgrad
  - type: statistic
    entity: sensor.smart_battery_planner_ersparnis_gesamt
    period: { calendar: { period: month } }
    stat_type: change
    name: Ersparnis diesen Monat
  - type: statistics-graph
    entities: [sensor.smart_battery_planner_ersparnis_gesamt]
    stat_types: [change]
    period: day
    days_to_show: 30
    chart_type: bar
```

## Wie gerechnet wird

- **Planung:** Dynamische Programmierung über alle Preis-Slots (15 min oder 60 min) und den Ladestand
  in 1-%-Schritten. Je Slot wird *Laden aus Netz*, *Halten* oder *Entladen* gewählt; PV-Überschuss
  lädt immer. Energie, die am Ende des Horizonts noch im Akku ist, wird mit dem Median-Preis bewertet.
  Alle 5 Minuten und zu jedem Viertelstundenwechsel wird neu geplant.
- **Ersparnis:** Geladene Energie kommt mit ihren Kosten in einen „Topf“ (Netz: Preis beim Laden,
  PV: Einspeisevergütung). Beim Entladen wird gespart: `entladene kWh × aktueller Preis − Kosten der
  verbrauchten Topf-Energie` (inkl. Verluste).
- **Sicherheit:** Ohne Preise oder Ladestand wird nie aus dem Netz geladen. Beim Entladen/Deaktivieren
  der Integration wird das Netzladen ausgeschaltet. Schreibzugriffe nur bei Änderungen und mit
  Mindestabstand. Nach 3 h ohne Preise erscheint eine Reparaturmeldung.

### Lade- und Entladeleistung

Die maximale Lade- und Entladeleistung sind harte Grenzen im Planer: Pro Slot passt nur
`Leistung × Dauer` in bzw. aus der Batterie (15 min bei 800 W = 0,2 kWh). Reicht das günstigste
Zeitfenster nicht, um die benötigte Energie zu laden, werden zusätzlich die *nächstgünstigen*
Slots genutzt – und zwar nur so viele, wie sich nach Verlusten noch lohnen. Genauso verteilt sich
das Entladen: Kann die Batterie eine teure Spitze nicht allein abdecken, kommt der Rest aus dem Netz,
und der Plan berücksichtigt das.

**Bekannte Grenzen (v0.1):**
- Pro Slot wird mit voller Leistung geladen oder gar nicht. Wird mitten im Slot genug erreicht, stoppt
  die Neuplanung (alle 5 min) das Laden.
- Das Abflachen der Ladeleistung kurz vor voll (CC/CV, oft ab ca. 90 %) ist nicht modelliert. Ggf.
  den maximalen Ladestand etwas niedriger oder die Ladeleistung realistischer ansetzen.

## Ressourcen (Raspberry Pi / Home Assistant Yellow)

Keine Zusatzpakete (kein numpy/pandas/cvxpy). Eine Planung für 36 h in 15-min-Schritten dauert
< 0,1 s und läuft im Executor, nicht im Event-Loop. Die Verbrauchsstatistik wird einmal täglich
gelesen, Zustände werden verzögert gespeichert (schont den Flash-Speicher), große Attribute werden
nicht in die Datenbank geschrieben.

---

## English summary

Smart Battery Planner plans and controls a home battery from dynamic prices (Tibber, Nord Pool,
any sensor with price forecast attributes), PV forecast (energy forecast integrations) and a
consumption profile learned from long-term statistics. It controls any brand through generic
`switch`/`number` entities (optional zero-export regulation), measures the real round-trip efficiency
automatically and tracks savings split into grid arbitrage and PV. Install as a HACS custom
repository, configure everything in the UI. No external dependencies – runs fine on a Raspberry Pi.

## Development

```bash
pip install -r requirements_test.txt
pytest
```

License: [MIT](LICENSE)
