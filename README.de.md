# Smart Battery Planner

[English](README.md) · **Deutsch**

[Einrichtung](docs/de/setup.md) · [Empfohlene Einstellungen](docs/de/devices.md) ·
[Seitenleiste](docs/de/sidebar.md) · [Karten](docs/de/cards.md) · [Strategie](docs/de/strategy.md) ·
[Haushaltsgeräte und Großverbraucher](docs/de/appliances.md) · [Mehrere Batterien](docs/de/multiple-batteries.md) ·
[Modi, Entitäten und Automationen](docs/de/entities.md) · [So wird gerechnet](docs/de/calculation.md) ·
[Roadmap](docs/de/roadmap.md) ·
[Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372) ·
[Diagnose-Datei](docs/de/sidebar.md#diagnose) · [FAQ](FAQ.md) · [CHANGELOG](CHANGELOG.md)

[![hassfest](https://github.com/xaxix/smart-battery-planner/actions/workflows/hassfest.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/hassfest.yml)
[![HACS](https://github.com/xaxix/smart-battery-planner/actions/workflows/hacs.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/hacs.yml)
[![Tests](https://github.com/xaxix/smart-battery-planner/actions/workflows/tests.yml/badge.svg)](https://github.com/xaxix/smart-battery-planner/actions/workflows/tests.yml)
[![CodeFactor](https://www.codefactor.io/repository/github/xaxix/smart-battery-planner/badge)](https://www.codefactor.io/repository/github/xaxix/smart-battery-planner)
[![Quality Scale: Platin-Regeln erfüllt](https://img.shields.io/badge/Quality%20Scale-Platin--Regeln%20erf%C3%BCllt-8e9aaf)](#qualitätsstufe)
[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz)
[![Release](https://img.shields.io/github/v/release/xaxix/smart-battery-planner)](https://github.com/xaxix/smart-battery-planner/releases)
[![Downloads aktuelles Release](https://img.shields.io/github/downloads/xaxix/smart-battery-planner/latest/total?label=Downloads%20aktuelles%20Release)](https://github.com/xaxix/smart-battery-planner/releases/latest)
[![Community Forum](https://img.shields.io/badge/Home%20Assistant-Community%20Forum-41BDF5?logo=home-assistant&logoColor=white)](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)

**Dein Heimspeicher lädt, wenn Strom billig ist, und versorgt das Haus, wenn er teuer ist.**

Smart Battery Planner ist eine Erweiterung („Integration“) für Home Assistant. Sie kennt die Strompreise der
nächsten Stunden, die Vorhersage für deinen Solarstrom und deinen üblichen Verbrauch. Daraus plant sie für
jede Viertelstunde, was die Batterie am besten tut:

- **Laden:** Strom ist gerade billig, die Batterie lädt aus dem Netz.
- **Halten:** Die Batterie gibt nichts ab und spart ihren Strom für teurere Stunden auf. Sonnenstrom lädt sie
  weiter.
- **Entladen:** Strom ist teuer, die Batterie versorgt das Haus.

Auf Wunsch schaltet sie die Batterie selbst, sonst zeigt sie dir nur, was sich lohnt. Dazu siehst du,
**wie viel Geld die Batterie spart**.

**Passt das zu mir?** Ja, wenn du eine Batterie hast, deren Ladestand in Home Assistant erscheint, und einen
Stromtarif, dessen Preis sich im Lauf des Tages ändert (z. B. Tibber). Am meisten bringt der Planer, wenn die Batterie
auch aus dem Netz laden kann. Ob das geht, steht im Datenblatt oder in der App des Herstellers. Lädt sie nur mit
Solarstrom, plant er, wann sie ihn am besten wieder abgibt. Hersteller werden hier nur als Beispiele genannt.

![Seite Batterieplaner in der Seitenleiste: Kacheln mit Aktion, Ladestand, Strompreis, Ersparnis und Wirkungsgrad, darunter das Diagramm mit Preisen, geplantem Laden und Entladen, PV-Prognose und Ladestand](assets/panel-preview.png)

## Was sie macht

- **Plant bis zu 48 Stunden voraus** – so weit, wie Strompreise bekannt sind. Beim Speichern geht immer etwas
  Strom verloren. Aus dem Netz geladen wird nur, wenn du trotz dieser Verluste Geld sparst.
- **Rechnet Sonne und Verbrauch mit ein.** Deinen üblichen Verbrauch lernt sie aus den Daten deines
  Stromzählers. Hast du Solarmodule (Photovoltaik, kurz PV), lernt sie auch, ob die Vorhersage bei dir
  zu hoch oder zu niedrig liegt.
- **Steuert die Batterie selbst** – wenn sie sich in Home Assistant schalten lässt. Sonst gibt sie
  Empfehlungen, die du von Hand oder mit eigenen Automationen umsetzt.
- **Zeigt, was es bringt:** die Ersparnis in Euro, wie viel vom geladenen Strom wieder herauskommt (Wirkungsgrad) und eine
  [Bilanz](docs/de/sidebar.md#bilanz) mit und ohne Batterie.
- **Erklärt sich selbst:** Die [Diagnose](docs/de/sidebar.md#diagnose) sagt, warum die Batterie heute
  Nacht lädt oder nicht, und prüft die Einrichtung.
- **Startet Waschmaschine, Trockner und Geschirrspüler zur günstigsten Zeit** (optional) –
  siehe [Haushaltsgeräte](docs/de/appliances.md).
- **Plant Wärmepumpe und Wallbox mit ein** (optional) – siehe
  [Großverbraucher](docs/de/appliances.md#großverbraucher).
- **Rechnet mit mehreren PV-Anlagen und Wechselrichtern** (optional) – zum Beispiel Solarmodule auf Dach und Garage.
  Jede PV-Anlage bekommt ihre eigene Vorhersage, siehe [Einrichtung](docs/de/setup.md#später-ändern).
- **Plant weiter, wenn die Batterie die Verbindung verliert** – wichtig bei Geräten, die nur über das Internet mit
  Home Assistant sprechen, siehe [Cloud-Batterien](docs/de/devices.md#cloud-batterien).

Fürs Dashboard sind vier Karten dabei:

| [Energiefluss](docs/de/cards.md#karte-energiefluss) | [Günstige Zeiten](docs/de/cards.md#karte-günstige-zeiten) |
|:---:|:---:|
| ![Karte Energiefluss: das Haus mit seinem Verbrauch, darum PV, Netz und Batterie](assets/flow-card-preview.png) | ![Karte Günstige Zeiten: Strompreis jetzt, Empfehlung und die günstigsten Zeitfenster](assets/price-card-preview.png) |
| Was passiert gerade, woher kommt der Strom? | Wann lohnt sich Waschen oder Spülen? |

![Karte Geplante Geräte: der Trockner läuft und ist zu 64 % fertig, der Geschirrspüler startet morgen, das Auto lädt noch gut eine Stunde](assets/devices-card-preview.png)

[Geplante Geräte](docs/de/cards.md#karte-geplante-geräte): Was läuft gerade, wie lange noch, und was startet wann?

- **Restdauer auf einen Blick:** Bei laufenden Haushaltsgeräten siehst du Fortschritt, Restdauer und Ende. Lädt das
  Auto an der Wallbox (Ladestation), siehst du, wie lange es noch dauert und wie viel Strom noch fehlt.
- **Geplante Starts:** Der Planer sucht die günstigste Zeit. Die Karte zeigt sie mit Verbrauch und ungefähren Kosten.
- **Balken:** Grün zeigt, wie weit ein Gerät ist. Blau zeigt, wann es läuft oder lädt, passend zu den Uhrzeiten oben.
- **Nur da, wenn du sie brauchst:** Mit einem Schalter in den Einstellungen der Karte verschwindet sie vom Dashboard,
  solange nichts läuft oder geplant ist.

Welche Geräte passen und wie du sie anlegst, steht unter [Haushaltsgeräte](docs/de/appliances.md).

![Karte Batterieplan mit Strompreisen, geplanten Aktionen, PV und Ladestand](assets/card-preview.png)

[Batterieplan](docs/de/cards.md#karte-batterieplan): Preise, Plan, PV und Ladestand in einem Diagramm.

## Was du brauchst

Smart Battery Planner, hier kurz „der Planer“ genannt, misst nichts selbst. Er nutzt Messwerte und Schalter, die in
Home Assistant schon da sind, zum Beispiel aus der Integration deines Batterieherstellers. Ob deine dabei ist, siehst
du unter *Einstellungen → Geräte & Dienste*.

| | Was | Beispiel |
|---|---|---|
| **nötig** | Ladestand der Batterie in % (oft „SoC“ genannt) | aus der Integration der Batterie oder des Wechselrichters |
| **nötig** | Strompreise, auch für die nächsten Stunden | Tibber; bei anderen Tarifen eine Integration für Börsenpreise, z. B. Nord Pool oder EPEX Spot |
| **nötig** | Größe der Batterie und wie schnell sie lädt und entlädt; steht im Datenblatt, du trägst es von Hand ein | 2 kWh, 800 W, 800 W |
| empfohlen | Messgerät am Hauptzähler, um deinen Verbrauch zu lernen | Shelly 3EM, Tibber Pulse, HomeWizard, IR-Lesekopf |
| empfohlen | bei Solarmodulen: Vorhersage für deinen Solarstrom (PV-Prognose) | Forecast.Solar, Solcast, Open-Meteo Solar Forecast |
| empfohlen | Zähler der Batterie, für die Ersparnis | insgesamt geladene und entladene Energie in kWh |
| für die Steuerung | etwas, womit Home Assistant die Batterie schalten kann; ohne das gibt es Empfehlungen | smarte Steckdose vor dem Ladekabel, einstellbare Leistung, Betriebsmodus |
| optional | Haushaltsgeräte, Wärmepumpe, Wallbox | Miele, Home Connect (Bosch, Siemens), Mess-Steckdose |

Dazu Home Assistant mit **HACS**, dem Community-Store für Erweiterungen – siehe [hacs.xyz](https://hacs.xyz).

> **Tipp:** Richte die Strompreise (z. B. Tibber) und die Solar-Vorhersage zuerst in Home Assistant ein. Dann
> findet die Einrichtung beides von selbst.

## Installation und Einrichtung

1. **Herunterladen:** In Home Assistant HACS öffnen (ab Home Assistant 2026.11: *Einstellungen →
   Marketplace*), „Smart Battery Planner“ suchen und herunterladen.
2. **Home Assistant neu starten** – auch nach jedem Update.
3. **Hinzufügen:** *Einstellungen → Geräte & Dienste → Integration hinzufügen →* „Smart Battery Planner“.
4. **Fragen beantworten:** Zuerst wählst du, wie deine Batterie angeschlossen ist. Danach sind die Felder für
   Batterie, Strompreis, Steuerung und Messung soweit möglich ausgefüllt. Du prüfst und ergänzt.
   Willst du ganz sicher erst zusehen, lass die Felder zum Steuern (*Schalter Netzladen*, *Entladeleistung*,
   *Modus-Auswahl*) noch leer und trage sie später nach.
5. **Erst einmal zuschauen:** Öffne links in der Seitenleiste **Batterieplaner** und stelle in der Kachel
   *Modus* **Nur empfehlen** ein. Sonst schaltet der Planer die Batterie sofort selbst, wenn du bei der
   Einrichtung eine Steuerung eingetragen hast. Schau dir den Plan einen Tag lang an. Passt alles, stellst du
   auf **Automatisch**.

**Hat es geklappt?** Dann zeigt die Seite *Batterieplaner* den Ladestand, den Strompreis und ein Diagramm mit dem
Plan. Fehlt etwas, sagt der Reiter *Diagnose*, woran es liegt.

Welches Gerät in welches Feld gehört, zeigt [Einrichtung](docs/de/setup.md) mit einem Schaubild. Fertige Beispiele, z.
B. für EcoFlow und Hybrid-Wechselrichter, stehen unter [Empfohlene Einstellungen](docs/de/devices.md).

## Die ersten Tage

- **Verbrauch:** Zeichnet Home Assistant deinen Stromzähler schon länger auf, ist die Verbrauchsprognose sofort da. Ab
  zwei Wochen Daten unterscheidet sie nach Wochentagen. Ohne Daten rechnet sie mit der *Grundlast*: dem Strom, den
  dein Haus immer braucht, z. B. für Kühlschrank und Router. Voreingestellt sind 300 W. Ändern kannst
  du sie unter *Batterieplaner → Einstellungen → Hausverbrauch*.
- **Preise:** Die Preise für morgen kommen meist am frühen Nachmittag. Dann reicht der Plan bis zum Ende des
  Folgetags.
- **Ersparnis:** Sie zählt, sobald die Batterie das Haus versorgt. Dafür müssen die beiden Zähler der Batterie
  (geladene und entladene Energie) eingetragen sein.
- **Wirkungsgrad:** Er sagt, wie viel vom geladenen Strom wieder herauskommt. Voreingestellt sind 85 %. Der
  erste Messwert entsteht meist, wenn die Batterie ein- bis zweimal voll und wieder leer war, bei viel Sonne auch später.
  Gerechnet wird mit ihm ab der dritten Messung.

> **Tipp:** Lädt die Batterie anders als erwartet, steht der Grund unter *Batterieplaner → Diagnose*.

## So hängt alles zusammen

![Überblick: Strompreise, PV-Prognose, Stromzähler, Batterie, Wechselrichter und Haushaltsgeräte fließen in den Planer; heraus kommen Steuerung, günstig gestartete Geräte, Ersparnis, Wirkungsgrad, Seitenleiste mit Karten und Sensoren](assets/overview.svg)

## Dokumentation

| Seite | Inhalt |
|---|---|
| [Einrichtung](docs/de/setup.md) | Alle Schritte und Felder, Schaubild, Anwesenheit und Urlaub, Entfernen, Begriffe |
| [Empfohlene Einstellungen](docs/de/devices.md) | Beispiele je Gerät, Cloud-Batterien |
| [Seitenleiste](docs/de/sidebar.md) | Übersicht, Verlauf & Plan, Bilanz, Geräte, Einstellungen, Diagnose |
| [Karten](docs/de/cards.md) | Batterieplan, Günstige Zeiten, Geplante Geräte, Energiefluss, E-Ink-Displays |
| [Strategie](docs/de/strategy.md) | Zusätzliche Laderegeln, Sonnenstrom netzfreundlich speichern |
| [Haushaltsgeräte und Großverbraucher](docs/de/appliances.md) | Geräte günstig starten, Wärmepumpe, Wallbox |
| [Mehrere Batterien](docs/de/multiple-batteries.md) | Mehrere Batterien an einem Stromzähler |
| [Modi, Entitäten und Automationen](docs/de/entities.md) | Was jeder Modus und jeder Sensor bedeutet, fertige Automationen |
| [So wird gerechnet](docs/de/calculation.md) | Für Neugierige: Planung, Ersparnis, Lernen, Sicherheit |
| [Eigene Designs](docs/de/designs.md) | Die Karte „Energiefluss“ selbst gestalten, ohne Programmieren |
| [Übersetzen](docs/de/translating.md) | Die Oberfläche in deine Sprache übersetzen, ohne Programmieren |
| [Roadmap](docs/de/roadmap.md) | Was als Nächstes kommt |

## Hilfe und Austausch

- [FAQ](FAQ.md) – häufige Fragen und was hilft, wenn etwas nicht passt
- [Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372) – Fragen, Erfahrungen und Wünsche. Brauchst du Hilfe, füge den
  [Kurzbericht](docs/de/sidebar.md#kurzbericht-fürs-forum) in deinen Beitrag ein.
- [CHANGELOG](CHANGELOG.md) – Änderungen je Version

## Entwicklung

### Qualitätsstufe

Home Assistant bewertet Integrationen mit der [Integration Quality
Scale](https://contributors.home-assistant.io/core/quality-scale/). Eingestuft werden dort nur Integrationen, die zu
Home Assistant selbst gehören. Das Abzeichen oben ist deshalb **kein offizielles Siegel**, sondern sagt: Die
Integration erfüllt die Regeln bis Platin. Den Stand jeder Regel zeigt
[`quality_scale.yaml`](https://github.com/xaxix/smart-battery-planner/blob/main/custom_components/smart_battery_planner/quality_scale.yaml).
Tests, strenge Typprüfung, hassfest und HACS laufen bei jeder Änderung.

### Mitmachen

Einstellungen für dein Gerät ergänzt du unter [Empfohlene Einstellungen](docs/de/devices.md#dein-gerät-ergänzen),
Blueprints für Haushaltsgeräte beschreibt [diese Anleitung](blueprints/README.md). Tests ausführen:

```bash
pip install -r requirements_test.txt
pytest
```

Lizenz: [MIT](LICENSE)
