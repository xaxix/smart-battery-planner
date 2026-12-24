# Smart Battery Planner

[English](README.md) · **Deutsch**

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

Smart Battery Planner ist eine Integration für Home Assistant. Sie schaut sich die Strompreise der
nächsten Stunden an, die Sonnenprognose und deinen üblichen Verbrauch und berechnet daraus, wann sich
Laden, Aufheben und Entladen am meisten lohnt. Auf Wunsch schaltet sie die Batterie selbst. Dazu siehst
du, **wie viel Geld die Batterie spart**.

Sie passt zu jeder Batterie, die sich in Home Assistant anzeigen lässt – vom Balkonkraftwerk-Speicher
bis zum Hybrid-Wechselrichter. Hersteller werden hier nur als Beispiele genannt.

![Seite Batterieplaner in der Seitenleiste: Kacheln mit Aktion, Ladestand, Strompreis, Ersparnis und Wirkungsgrad, darunter das Diagramm mit Preisen, geplantem Laden und Entladen, PV-Prognose und Ladestand](assets/panel-preview.png)

## Was sie macht

- **Plant bis zu 48 Stunden voraus** – so weit, wie Strompreise bekannt sind. Aus dem Netz geladen wird
  nur, wenn es sich nach Abzug der Speicherverluste lohnt.
- **Rechnet Sonne und Verbrauch mit ein.** Den Verbrauch lernt sie aus den Daten deines Stromzählers,
  die PV-Prognose gleicht sie mit der gemessenen Erzeugung ab.
- **Steuert die Batterie selbst** – oder gibt Empfehlungen, die du in eigenen Automationen nutzt.
- **Zeigt, was es bringt:** Ersparnis in Euro, gemessener Wirkungsgrad und eine
  [Bilanz](docs/de/sidebar.md#bilanz) mit und ohne Batterie.
- **Erklärt sich selbst:** Die [Diagnose](docs/de/sidebar.md#diagnose) sagt, warum die Batterie heute
  Nacht lädt oder nicht, und prüft die Einrichtung.
- **Startet Waschmaschine, Trockner und Geschirrspüler zur günstigsten Zeit** (optional) –
  siehe [Haushaltsgeräte](docs/de/appliances.md).
- **Rechnet Wärmepumpe und Wallbox getrennt** (optional) – siehe
  [Großverbraucher](docs/de/appliances.md#großverbraucher).
- **Plant weiter, wenn die Batterie die Verbindung verliert** – wichtig bei Geräten, die über eine Cloud
  angebunden sind, siehe [Cloud-Batterien](docs/de/devices.md#cloud-batterien).

Fürs Dashboard sind vier Karten dabei:

| [Energiefluss](docs/de/cards.md#karte-energiefluss) | [Günstige Zeiten](docs/de/cards.md#karte-günstige-zeiten) |
|:---:|:---:|
| ![Karte Energiefluss: das Haus mit seinem Verbrauch, darum PV, Netz und Batterie](assets/flow-card-preview.png) | ![Karte Günstige Zeiten: Strompreis jetzt, Empfehlung und die günstigsten Zeitfenster](assets/price-card-preview.png) |
| Was passiert gerade, woher kommt der Strom? | Wann lohnt sich Waschen oder Spülen? |

Die Karte [Geplante Geräte](docs/de/cards.md#karte-geplante-geräte) zeigt, wann deine Haushaltsgeräte laufen und das Auto lädt.

![Karte Batterieplan mit Strompreisen, geplanten Aktionen, PV und Ladestand](assets/card-preview.png)

[Batterieplan](docs/de/cards.md#karte-batterieplan): Preise, Plan, PV und Ladestand in einem Diagramm.

## Was du brauchst

Die Integration nutzt Messwerte und Schalter, die andere Integrationen in Home Assistant schon
bereitstellen, z. B. die deines Batterieherstellers.

| | Was | Beispiel |
|---|---|---|
| **nötig** | Ladestand der Batterie in % | EcoFlow, SoC des Wechselrichters |
| **nötig** | Strompreise mit Vorschau | Tibber, Nord Pool, EPEX Spot, ENTSO-E |
| **nötig** | Kapazität sowie Lade- und Entladeleistung der Batterie | 2 kWh, 800 W, 800 W |
| empfohlen | Netzleistung am Hauptzähler, um den Verbrauch zu lernen | Shelly 3EM, Tibber Pulse, HomeWizard, IR-Lesekopf |
| empfohlen | PV-Prognose bei einer PV-Anlage | Forecast.Solar, Solcast, Open-Meteo Solar Forecast |
| empfohlen | Energiezähler der Batterie, für Ersparnis und Wirkungsgrad | geladene und entladene Energie in kWh |
| optional | Schalter, Leistung oder Betriebsmodus der Batterie, damit sie gesteuert wird | Schalter Netzladen, Entladeleistung |
| optional | Haushaltsgeräte, Wärmepumpe, Wallbox | Miele, Home Connect, Mess-Steckdose, evcc |

Dazu Home Assistant mit **HACS**, dem Community-Store für Erweiterungen – siehe [hacs.xyz](https://hacs.xyz).

> **Tipp:** Richte die Preisquelle (z. B. Tibber) und die PV-Prognose zuerst in Home Assistant ein. Dann
> findet der Assistent beides automatisch.

## Installation und Einrichtung

1. **Herunterladen:** In Home Assistant HACS öffnen (ab Home Assistant 2026.11: *Einstellungen →
   Marketplace*), „Smart Battery Planner“ suchen und herunterladen.
2. **Home Assistant neu starten** – auch nach jedem Update.
3. **Hinzufügen:** *Einstellungen → Geräte & Dienste → Integration hinzufügen →* „Smart Battery Planner“.
4. **Fragen beantworten:** Der Assistent fragt, wie deine Anlage aufgebaut ist, und füllt danach die Felder
   für Batterie, Strompreis, Steuerung und Messung passend vor. Du prüfst und ergänzt.
5. **Mit „Nur empfehlen“ starten:** Stelle den *Modus* so ein und beobachte den Plan einen Tag lang. Passt
   alles, stellst du auf *Automatisch*.

Welches Gerät in welches Feld gehört, zeigt [Einrichtung](docs/de/setup.md) mit einem Schaubild. Fertige
Beispiele, z. B. für EcoFlow und Hybrid-Wechselrichter, stehen unter
[Empfohlene Einstellungen](docs/de/devices.md).

## Die ersten Tage

- **Verbrauch:** Zeichnet Home Assistant deinen Stromzähler schon länger auf, ist die Verbrauchsprognose
  sofort da. Ab zwei Wochen Daten unterscheidet sie nach Wochentagen. Ohne Daten gilt die *Grundlast*
  (Standard 300 W).
- **Preise:** Die Preise für morgen kommen meist am frühen Nachmittag. Dann reicht der Plan bis zum Ende des
  Folgetags.
- **Ersparnis:** Sie zählt, sobald Energie aus der Batterie kommt.
- **Wirkungsgrad:** Der erste Messwert entsteht meist nach ein bis zwei vollen Zyklen. Bis dahin gilt der
  eingetragene Wert (Standard 85 %).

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
| [Strategie](docs/de/strategy.md) | Zusätzliche Laderegeln, netzdienliches PV-Laden |
| [Haushaltsgeräte und Großverbraucher](docs/de/appliances.md) | Geräte günstig starten, Wärmepumpe, Wallbox, evcc |
| [Mehrere Batterien](docs/de/multiple-batteries.md) | Mehrere Systeme an einem Zähler |
| [Modi, Entitäten und Automationen](docs/de/entities.md) | Modi, Aktionen, Sensoren, fertige Automationen |
| [So wird gerechnet](docs/de/calculation.md) | Planung, Ersparnis, Lernen, Sicherheit |

## Hilfe und Austausch

- [FAQ](FAQ.md) – häufige Fragen und was hilft, wenn etwas nicht passt
- [Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372) – Fragen, Erfahrungen und Wünsche. Für die Fehlersuche hilft die
  [Diagnose-Datei](docs/de/sidebar.md#diagnose).
- [CHANGELOG](CHANGELOG.md) – Änderungen je Version

## Entwicklung

### Qualitätsstufe

Home Assistant bewertet Integrationen mit der
[Integration Quality Scale](https://contributors.home-assistant.io/core/quality-scale/). Eingestuft werden
dort nur Integrationen, die zu Home Assistant selbst gehören. Das Abzeichen oben ist deshalb **kein
offizielles Siegel**, sondern sagt: Die Integration erfüllt die Regeln bis Platin. Den Stand jeder Regel zeigt
[`quality_scale.yaml`](https://github.com/xaxix/smart-battery-planner/blob/main/custom_components/smart_battery_planner/quality_scale.yaml).
Tests, strenge Typprüfung, hassfest und HACS laufen bei jeder Änderung.

### Mitmachen

Einstellungen für dein Gerät ergänzt du unter
[Empfohlene Einstellungen](docs/de/devices.md#dein-gerät-ergänzen), Blueprints für Haushaltsgeräte beschreibt
[diese Anleitung](blueprints/README.md). Tests ausführen:

```bash
pip install -r requirements_test.txt
pytest
```

Lizenz: [MIT](LICENSE)
