# Smart Battery Planner

[![hassfest](https://github.com/xaxix/smart-battery-planner/actions/workflows/hassfest.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/hassfest.yml)
[![HACS](https://github.com/xaxix/smart-battery-planner/actions/workflows/hacs.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/hacs.yml)
[![Tests](https://github.com/xaxix/smart-battery-planner/actions/workflows/tests.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/tests.yml)
[![CodeFactor](https://www.codefactor.io/repository/github/xaxix/smart-battery-planner/badge)](https://www.codefactor.io/repository/github/xaxix/smart-battery-planner)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Release](https://img.shields.io/github/v/release/xaxix/smart-battery-planner)](https://github.com/xaxix/smart-battery-planner/releases)

Home-Assistant-Integration, die einen Heimspeicher (z. B. am Balkonkraftwerk) **mit dynamischen
Strompreisen, PV-Prognose und gelerntem Verbrauch** plant und steuert – und zeigt, **wie viel du
dadurch sparst** und **wie effizient deine Batterie wirklich ist**.

> **Herstellerneutral:** Die Integration arbeitet ausschließlich mit Entitäten, die bereits in deinem
> Home Assistant vorhanden sind – egal von welchem Hersteller Batterie, Wechselrichter, Stromzähler
> oder Stromtarif stammen. Sie arbeitet vollständig lokal mit diesen Entitäten.
> EcoFlow, Tibber, Shelly & Co. werden in dieser Anleitung **nur als Beispiele** genannt.

*English summary below.* · [FAQ & empfohlene Einstellungen](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md) · [Änderungen je Version (CHANGELOG)](CHANGELOG.md)

<p align="center"><img src="custom_components/smart_battery_planner/brand/logo.png" alt="Smart Battery Planner" width="400"></p>

<p align="center"><img src="assets/overview.svg" alt="Überblick: Strompreise, PV-Prognose, Stromzähler, Batterie und Wechselrichter fließen in den Planer; er lernt den Verbrauch, berechnet den Plan, wendet Regeln an und sichert den Ladestand ab; heraus kommen Steuerung, Sensoren, Ersparnis, Wirkungsgrad und eine Dashboard-Karte" width="900"></p>

## Was sie macht

- **Plant Laden und Entladen** für die nächsten bis zu 48 h (so weit Preise bekannt sind).
  Statt fester Schwellen („günstigste 30 %“) rechnet sie den echten Break-even inklusive
  Lade-/Entladeverlusten und Batterieverschleiß: Geladen wird nur, wenn
  `Preis jetzt ÷ Wirkungsgrad + Verschleiß < Preis, zu dem die Energie später gebraucht wird`.
- **Hält die Batterie zurück** für teure Stunden (z. B. Abendspitze), statt sie mittags leer zu fahren.
- **Berücksichtigt die PV-Prognose** (Forecast.Solar, Solcast, Open-Meteo …): Wenn die Sonne die
  Batterie ohnehin füllt, lädt die Integration entsprechend weniger aus dem Netz.
- **Lernt deinen Verbrauch** pro Wochentag und Stunde aus der Home-Assistant-Langzeitstatistik
  deines Stromzählers (jeder Leistungssensor, z. B. Shelly 3EM, Tibber Pulse, HomeWizard, IR-Lesekopf).
- **Steuert selbst** – über beliebige `switch`-, `number`- und `select`-Entitäten oder Helfer jeder Batterie
  (z. B. EcoFlow, Zendure, Anker SOLIX, Growatt, Victron …), optional mit **Nulleinspeisung**
  (Entladeleistung folgt dem Zähler).
- **Feste Regeln zusätzlich zur Kostenoptimierung:** Mindest-Preisvorteil, „Immer laden unter“
  einer Preisschwelle und volles Laden bei negativen Preisen – jeweils in den günstigsten Abschnitten
  einer Phase.
- **Netzdienliches PV-Laden (optional):** PV-Strom zuerst einspeisen, wenn es dem Netz hilft
  (Börsenpreis, eigene PV-Spitze oder eigenes Netzsignal), und die Batterie später laden – mit
  Reserve, damit sie sicher voll wird.
- **Misst den Wirkungsgrad automatisch**: Immer wenn die Batterie wieder den gleichen Ladestand
  erreicht und dazwischen genug Energie geflossen ist, ergibt `entladen ÷ geladen` den echten
  Gesamtwirkungsgrad. Der Median der letzten Messungen fließt (optional) in die Planung ein.
- **Wertet die Ersparnis aus** – getrennt nach *günstigem Netzladen* und *PV* – für heute und gesamt,
  als Langzeitstatistik nutzbar (Monats-/Jahreswerte über die Statistik-Karte).
- **Eigene Dashboard-Karte:** Strompreise, geplante Aktionen, PV (Prognose und Ist) und Ladestand
  in einem Diagramm – wird mitgeliefert und automatisch eingebunden.
- **Mehrere Batterien/Systeme** an einem Zähler: Verbrauch und Nulleinspeisung werden aufgeteilt.
- **Robust bei Cloud-Geräten:** zweiter Ladestand-Sensor als Ersatz, Erkennung veralteter Werte und
  Fortschreiben des Ladestands über die Energiebilanz, wenn die Batterie keine Verbindung hat.
- **Einfache Einrichtung:** Assistent mit automatischer Erkennung passender Entitäten, Einheit und
  Beispiel bei jedem Feld, später änderbar über ein Menü mit allen Bereichen.

## Installation (HACS / Marketplace)

1. In Home Assistant **HACS** (ab 2026.11: *Einstellungen → Marketplace*) öffnen.
2. Menü ⋮ → **Benutzerdefinierte Repositories** → `https://github.com/xaxix/smart-battery-planner`,
   Typ **Integration**.
3. „Smart Battery Planner“ installieren und Home Assistant neu starten (auch nach jedem Update).
4. *Einstellungen → Geräte & Dienste → Integration hinzufügen → Smart Battery Planner*.

## Einrichtung

Alles läuft über die Oberfläche. **Später ändern:** *Geräte & Dienste → Smart Battery Planner →
Konfigurieren* öffnet ein Menü mit allen Bereichen (Batterie, Strompreis, Strategie, Steuerung,
Messung & Prognose). Bereich wählen, anpassen, zurück im Menü **Speichern** wählen. Auch der
Ladestand-Sensor lässt sich dort tauschen.

**Automatische Erkennung:** Beim Start des Assistenten durchsucht die Integration deine Installation
nach passenden Entitäten – anhand von Gerätetyp (Batterie, Leistung, Energie), Einheit und Namen.
Für verbreitete Integrationen (u. a. EcoFlow Cloud, Zendure, Anker SOLIX, Tibber, Shelly, HomeWizard,
Nord Pool, Forecast.Solar, Solcast) gibt es zusätzliche Erkennungsregeln; Geräte anderer Hersteller
werden genauso gefunden, sofern ihre Entitäten sinnvoll benannt sind. Der Assistent zeigt, was erkannt
wurde, und füllt alle Schritte vor – **bitte jeden Vorschlag prüfen**, nichts wird ungefragt übernommen.

Die Einrichtung führt durch vier Schritte. Jeder Schritt zeigt nur die wichtigsten Felder; selten
benötigte Einstellungen liegen im eingeklappten Abschnitt **„Erweitert“** und starten mit sinnvollen
Standardwerten.

| Schritt | sichtbar | unter „Erweitert“ |
|---|---|---|
| **Batterie** | Ladestand-Sensor, nutzbare Kapazität, max. Lade- und Entladeleistung | min./max. Ladestand, Wirkungsgrad, gemessenen Wirkungsgrad verwenden, zweiter Ladestand-Sensor, Ladestand bei Ausfällen schätzen |
| **Strompreis** | Preisquelle: Tibber, Nord Pool oder ein Sensor mit Preisprognose-Attributen (z. B. Nord Pool HACS, EPEX Spot, ENTSO-E) | Zusatzkosten und MwSt. (für reine Börsenpreise), Einspeisevergütung |
| **Steuerung** | Schalter und Leistung fürs Netzladen, Entladeleistung, **Modus-Auswahl** (Optionen werden danach den Aktionen zugeordnet). Leer lassen = nur Empfehlungen | Schalter Entladen, feste Leistung oder Nulleinspeisung, Mindestabstand zwischen Änderungen |
| **Messung & Prognose** | Netzleistung, Wechselrichter-Ausgang, PV-Erzeugung, Energiezähler geladen/entladen, PV-Prognose | Einspeiseleistung, AC-Ladeleistung, Netz-Energiezähler, PV-Faktor, Grundlast, Lernzeitraum, Anteil am Hausverbrauch |

Die **Strategie** (Preisschwellen, negative Preise, netzdienliches Laden) startet mit Standardwerten und
wird bei Bedarf später im Menü der Optionen eingestellt – siehe [Strategie-Optionen](#strategie-optionen).

### Empfohlene Einstellungen

Konkrete Empfehlungen – z. B. für **EcoFlow PowerStream mit Delta/River** (inkl. Zuordnung des
„Power supply mode“), Hybrid-Wechselrichter und den Betrieb mit eigenen Automationen – stehen in der
**[FAQ](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md)**, zusammen mit Antworten auf häufige Fragen.

## Strategie-Optionen

Der Planer optimiert immer die Gesamtkosten. Im Schritt **Strategie** lassen sich zusätzliche Regeln
festlegen:

| Option | Wirkung | Typischer Wert |
|---|---|---|
| **Mindest-Preisvorteil** | So viel günstiger (nach Lade-/Entladeverlusten) muss das Laden als die spätere Nutzung sein, pro entladener kWh. Deckt Batterieverschleiß ab und verhindert Zyklen für ein paar Zehntel Cent. | 2 ct/kWh |
| **Immer laden unter** | In jeder Phase mit Preisen bis zu dieser Schwelle wird die Batterie bis zum max. Ladestand gefüllt – auch wenn der Plan keinen späteren Vorteil sieht. Geladen wird in den **günstigsten Abschnitten** der Phase, nicht unbedingt sofort. Leer = aus. | 5 ct/kWh |
| **Bei negativen Preisen voll laden** | Wie oben für Preise unter 0 ct/kWh: Die Batterie ist am Ende jeder negativen Phase voll, geladen wird bevorzugt in den negativsten Abschnitten. Hinweis: Endkundenpreise inkl. Netzentgelten (z. B. Tibber) werden selten negativ, auch wenn der Börsenpreis es ist. | an |
| **Gemessenen Wirkungsgrad verwenden** (Schritt Batterie) | Aus: Es gilt immer dein vorgegebener Wirkungsgrad, der gemessene wird nur angezeigt. | an |

### Netzdienliches PV-Laden (optional)

Wenn die Sonne die Batterie ohnehin füllt, ist es egal, *wann* sie geladen wird – für das Stromnetz
aber nicht. Mit dieser Option wird PV-Strom **zuerst eingespeist, wenn das dem Netz hilft**, und die
Batterie erst in den Stunden geladen, in denen Einspeisen am wenigsten nützt. So speist die Anlage
nicht genau zur Mittagsspitze ein, wenn ohnehin zu viel Strom im Netz ist.

Was „hilft dem Netz“ bedeutet, legt das **Netzsignal** fest:

- **Börsenpreis (Standard):** Niedrige oder negative Preise zeigen ein Überangebot (viel Sonne/Wind),
  hohe Preise Knappheit. Die Batterie lädt in den günstigsten PV-Stunden; in den teureren wird
  eingespeist. Berücksichtigt auch Wind und die überregionale Lage.
- **Eigene PV-Spitze:** Die Batterie nimmt die Stunden mit dem größten eigenen Überschuss auf –
  entlastet vor allem das Ortsnetz.
- **Eigener Sensor:** Ein beliebiger Sensor mit Prognose in den Attributen (z. B. Netzampel oder
  Grünstromindex), mit Angabe, ob ein hoher Wert Überschuss oder Mangel bedeutet. Ohne Prognose wird
  die eigene PV-Spitze verwendet.

**Sicherheit:** Früh eingespeist wird nur, wenn der prognostizierte PV-Überschuss bis Tagesende die
zum Füllen nötige Energie **plus Reserve** (Standard 30 %) abdeckt. Alle 5 Minuten wird mit dem
tatsächlichen Ladestand neu gerechnet – liefert die Sonne weniger als vorhergesagt, wird sofort
geladen. Beim Einspeisen folgt die Ausgangsleistung der PV-Erzeugung, die Batterie wird dabei nicht
entladen.

**Benötigt:** PV-Prognose, Sensor(en) für die aktuelle PV-Erzeugung (z. B. EcoFlow PowerStream
„Solar 1 Watts“ + „Solar 2 Watts“) und eine steuerbare Entladeleistung (Schritt Steuerung).

> Ehrlich gesagt: Bei 800 W ist die Wirkung einer einzelnen Anlage klein und für dich meist
> kostenneutral. Netzdienlich wird es, wenn viele so steuern – deshalb ist die Option standardmäßig aus.

## Mehrere Batterien / Systeme

Für jedes System eine eigene Instanz anlegen (*Integration hinzufügen → Smart Battery Planner*).
Jede Instanz hat ihr eigenes Gerät, eigene Entitäten, eigenen Plan und eigene Ersparnis-Auswertung.

Teilen sich mehrere Systeme **einen Stromzähler**:

- **Anteil am Hausverbrauch** (Schritt *Messung & Prognose*) aufteilen, z. B. je 50 %. Damit plant
  jede Batterie nur ihren Teil des Verbrauchs ein, und die **Nulleinspeisung** wird ebenfalls
  aufgeteilt – die Regler teilen sich die Arbeit.
- Bei **Wechselrichter-Ausgangsleistung** in jeder Instanz **alle** Wechselrichter auswählen, damit
  der Hausverbrauch richtig gelernt wird.
- Die **PV-Prognose** pro Instanz ggf. über den *Faktor PV-Prognose* auf die Module dieses Systems
  begrenzen.
- Steuer-Entitäten (Schalter, Lade-/Entladeleistung) können nur zu **einer** Instanz gehören; der
  Assistent verhindert Doppelbelegungen. Beim Anlegen einer weiteren Instanz schlägt die Erkennung
  nur Batterien vor, die noch keiner Instanz zugeordnet sind.

Eine Gesamt-Ersparnis über alle Systeme lässt sich mit dem Helfer *Sensoren kombinieren* (Summe)
aus den einzelnen *Ersparnis gesamt*-Sensoren bilden.

## Entitäten

| Entität | Bedeutung |
|---|---|
| `select.*_modus` | **Automatisch**, Nur empfehlen, Eigenverbrauch (nur PV und Entladen), Jetzt laden, Ladung halten |
| `sensor.*_aktion` | Aktuelle Aktion (Laden/Halten/Entladen/PV einspeisen); Attribut `plan` mit den nächsten Blöcken |
| `binary_sensor.*_aus_netz_laden` / `*_entladen_erlaubt` | Für eigene Automationen |
| `sensor.*_ziel_ladestand` | Geplanter Ladestand am Ende des nächsten Ladeblocks |
| `sensor.*_lade_schwellenpreis` | Bis zu diesem Preis lohnt sich Laden gerade |
| `sensor.*_aktueller_preis`, `*_kosten_gespeicherte_energie` | Preis jetzt / was die Energie im Akku gekostet hat |
| `sensor.*_ersparnis_gesamt`, `*_heute`, `*_durch_gunstiges_laden`, `*_durch_pv` | Auswertung |
| `sensor.*_erwartete_ersparnis_plan` | Was der aktuelle Plan gegenüber „ohne Batterie“ spart |
| `sensor.*_gemessener_wirkungsgrad` | Automatisch gemessen (Attribut `samples`) |
| `sensor.*_verbrauchsprognose_24_h`, `*_pv_prognose_24_h` | Grundlage der Planung |

## Dashboard-Karte (Planung als Diagramm)

Die Integration bringt eine eigene Karte mit und bindet sie automatisch ein. Nach dem
Neustart im Dashboard *Karte hinzufügen → „Smart Battery Planner“* wählen (oder YAML):

```yaml
type: custom:smart-battery-planner-card
entity: sensor.smart_battery_planner_aktion   # Aktions-Sensor deiner Instanz
title: Balkonspeicher                         # optional
hours: 24                                     # optional: nur die nächsten x Stunden
show_history: true                            # optional: heutigen Verlauf (Ist-Werte) zeigen
show_load: false                              # optional: Verbrauchsprognose einblenden
```

<p align="center"><img src="assets/card-preview.png" alt="Smart Battery Planner Karte" width="720"></p>

- **Strompreise** als Flächen vom heutigen Tag bis zum Ende der bekannten Preise. Vergangene Preise
  sind blass; in der Zukunft zeigt die Farbe die **geplante Aktion** (*Aus Netz laden*, *Entladen*,
  *PV einspeisen*).
- **PV:** Prognose als orange Kurve, heutige **Ist-Erzeugung** als grüne Fläche.
- **Ladestand:** heutiger Verlauf durchgezogen, Plan gestrichelt.
- **Kennzahlen:** aktuelle Aktion, nächstes Netzladen (mit Ziel-Ladestand) und Ø Ladepreis.
- Antippen/Überfahren zeigt Details je Viertelstunde; der Marker zeigt *Jetzt*.
- Die Ist-Werte kommen aus der Home-Assistant-Historie der eingerichteten Sensoren
  (Ladestand, PV-Erzeugung bzw. Wechselrichter-Ausgang).
- Bei mehreren Batterien einfach eine Karte pro Instanz anlegen.

Die Karte braucht den Sensor **„Aktion“** der Integration (er trägt die Plandaten). Wird versehentlich
ein anderer Sensor desselben Geräts gewählt, nutzt die Karte automatisch dessen Aktions-Sensor.

Nach jedem Update **Home Assistant neu starten** – erst dann lädt die neue Version und die Karte wird
angemeldet. Danach bei Bedarf App bzw. Browser neu laden (Frontend-Cache).

### Weitere Dashboard-Elemente

```yaml
type: vertical-stack
cards:
  - type: entities
    entities:
      - select.smart_battery_planner_modus
      - sensor.smart_battery_planner_ziel_ladestand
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

- **Günstige Phasen** (Schwelle / negative Preise) sind eine Zielvorgabe: Am Ende der Phase muss die
  Batterie voll sein. Der Optimierer wählt selbst die günstigsten Abschnitte dafür. Weil pro Abschnitt
  mit voller Leistung oder gar nicht geladen wird, kann ein kleiner Rest in einem etwas teureren
  Abschnitt landen – mit 15-min-Preisen ist das vernachlässigbar.
- **Planung:** Dynamische Programmierung über alle Preis-Slots (15 min oder 60 min) und den Ladestand
  in 1-%-Schritten. Je Slot wird *Laden aus Netz*, *Halten* oder *Entladen* gewählt; PV-Überschuss
  lädt die Batterie (mit netzdienlichem PV-Laden zu den dafür geplanten Zeiten). Energie, die am Ende des bekannten Zeitraums noch im Akku ist, wird vorsichtig mit dem niedrigsten
  bekannten Preis bewertet – so plant die Integration am Ende des Zeitraums vorsichtig, bis die Preise
  für den Folgetag vorliegen.
- **Ersparnis:** Geladene Energie kommt mit ihren Kosten in einen „Topf“ (Netz: Preis beim Laden,
  PV: Einspeisevergütung). Beim Entladen wird gespart: `entladene kWh × aktueller Preis − Kosten der
  verbrauchten Topf-Energie` (inkl. Verluste).
- **Neuplanung:** alle 5 Minuten, zu jedem Viertelstundenwechsel und sofort, sobald der Ladestand nach
  einem Aussetzer wieder vorliegt.
- **Ladestand bei Verbindungsabbrüchen:** Optional ein zweiter Ladestand-Sensor (z. B. der Wechselrichter);
  liefern beide einen Wert, gilt der zuletzt gemeldete – so fällt auf, wenn ein Cloud-Gerät nach einem
  Verbindungsabbruch seinen alten Wert stehen lässt. Fehlt jeder aktuelle Wert, schreibt die Integration
  den Ladestand bis zu 12 Stunden aus den gemessenen Leistungen fort (AC-Laden, Wechselrichter-Ausgang,
  PV) und gleicht ihn mit dem nächsten echten Wert wieder ab.
- **Sicherheit:** Aus dem Netz geladen wird nur mit aktuellem Ladestand und vorliegenden Preisen; sonst
  nutzt die Batterie den Eigenverbrauch. Beim Deaktivieren oder Neuladen der Integration wird das Netzladen
  ausgeschaltet. Geschaltet wird nur bei Änderungen und mit Mindestabstand. Fehlen Preise länger als
  3 Stunden, erscheint eine Reparaturmeldung.

### Lade- und Entladeleistung

Die maximale Lade- und Entladeleistung sind harte Grenzen im Planer: Pro Slot passt nur
`Leistung × Dauer` in bzw. aus der Batterie (15 min bei 800 W = 0,2 kWh). Reicht das günstigste
Zeitfenster nicht, um die benötigte Energie zu laden, werden zusätzlich die *nächstgünstigen*
Slots genutzt – und zwar nur so viele, wie sich nach Verlusten noch lohnen. Genauso verteilt sich
das Entladen: Kann die Batterie eine teure Spitze nicht allein abdecken, kommt der Rest aus dem Netz,
und der Plan berücksichtigt das.

**Beim Halten** reicht die Integration PV-Strom bis zur benötigten Leistung ins Haus durch (Entladeleistung
= aktuelle PV-Erzeugung, höchstens der Bedarf), sofern ein PV-Erzeugungssensor eingetragen ist; der
Überschuss lädt die Batterie. So deckt die Sonne den Verbrauch, und die gespeicherte Energie bleibt für
später.

**So wird geladen:** Je Zeitabschnitt lädt die Batterie mit der eingestellten Ladeleistung. Ist das
Ziel mitten im Abschnitt erreicht, beendet die nächste Neuplanung (spätestens nach 5 Minuten) das
Laden.

> **Tipp:** Viele Akkus laden kurz vor voll langsamer (oft ab etwa 90 %). Trage dann eine
> realistische Ladeleistung oder einen etwas niedrigeren maximalen Ladestand ein, damit der Plan zur
> tatsächlichen Ladekurve passt.

## Ressourcenschonend (Raspberry Pi / Home Assistant Yellow)

Die Integration nutzt ausschließlich die Bibliotheken, die Home Assistant mitbringt. Die Planung
läuft im Hintergrund (Executor) neben dem Event-Loop, die Verbrauchsstatistik wird einmal täglich
gelesen, Zustände werden verzögert gespeichert (schont den Flash-Speicher), und die großen
Plan-Attribute bleiben außerhalb der Datenbank.

---

## English summary

<p align="center"><img src="assets/overview-en.svg" alt="Overview: electricity prices, PV forecast, grid meter, battery and inverter feed the planner; it learns consumption, computes the plan, applies rules and secures the state of charge; the results are automatic control, sensors, savings, efficiency and a dashboard card" width="900"></p>

Smart Battery Planner plans and controls a home battery from dynamic prices (e.g. Tibber, Nord Pool
or any sensor with price forecast attributes), PV forecast (energy forecast integrations) and a
consumption profile learned from long-term statistics. It is **brand neutral**: it only uses entities
that already exist in Home Assistant and controls any battery through generic `switch`/`number`/`select`
entities (optional zero-export regulation). Brands mentioned in this README are examples only.

Features: cost-optimal schedule with break-even incl. losses and wear, always-charge threshold and
negative-price filling (in the cheapest slots of a phase), optional grid-friendly PV charging,
automatic round-trip efficiency measurement, savings tracking (grid arbitrage vs. PV), several
batteries on one meter, robust state of charge for cloud devices (fallback sensor, stale-value
detection, energy-balance estimate), a setup wizard with entity auto-detection and an options menu, and a
**bundled dashboard card** showing prices, planned actions, PV and state of charge in one chart.
Uses only libraries shipped with Home Assistant and is built to stay light on small systems such as
a Raspberry Pi. See the [FAQ](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md) (German) and the [CHANGELOG](CHANGELOG.md).

## Development

```bash
pip install -r requirements_test.txt
pytest
```

License: [MIT](LICENSE)
