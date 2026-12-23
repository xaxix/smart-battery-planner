# Smart Battery Planner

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
nächsten Stunden an (z. B. von Tibber), die Sonnenprognose und deinen üblichen Verbrauch – und
berechnet daraus, wann sich Laden, Aufheben und Entladen deiner Batterie am meisten lohnt. Auf Wunsch
schaltet sie die Batterie selbst. Dazu siehst du, **wie viel Geld die Batterie spart** und **wie viel
Energie beim Speichern wirklich verloren geht**.

Sie passt zu jeder Batterie, die sich in Home Assistant anzeigen lässt – vom Balkonkraftwerk-Speicher
bis zum Hybrid-Wechselrichter. Hersteller wie EcoFlow, Tibber oder Shelly werden hier nur als Beispiele
genannt.

<p align="center">
  <a href="#seitenleiste-batterieplaner"><img src="assets/panel-preview.png" alt="Seitenleiste Batterieplaner: Kacheln mit Aktion, Ladestand, Strompreis, Ersparnis und Wirkungsgrad, darunter das Diagramm mit Preisen, geplantem Laden und Entladen, PV-Prognose und Ladestand" width="860"></a><br>
  <b>Seite „Batterieplaner“ in der Seitenleiste</b> – Plan, Ersparnis, Wirkungsgrad, Verlauf und Diagnose
</p>

<table align="center">
  <tr>
    <td align="center" width="50%"><a href="#karte-energiefluss"><img src="assets/flow-card-preview.png" alt="Karte Energiefluss: das Haus mit seinem Verbrauch, darum PV, Netz und Batterie mit Leistung und laufenden Punkten in Flussrichtung" width="320"></a></td>
    <td align="center" width="50%"><a href="#karte-günstige-zeiten"><img src="assets/price-card-preview.png" alt="Karte Günstige Zeiten: Strompreis jetzt, Empfehlung und die günstigsten Zeitfenster" width="320"></a></td>
  </tr>
  <tr>
    <td align="center"><b>Karte „Energiefluss“</b><br>Was passiert gerade, woher kommt der Strom?</td>
    <td align="center"><b>Karte „Günstige Zeiten“</b><br>Wann lohnt sich Waschen oder Spülen?</td>
  </tr>
  <tr>
    <td align="center" colspan="2"><a href="#dashboard-karte"><img src="assets/card-preview.png" alt="Dashboard-Karte Batterieplan mit Preisen, Plan, PV und Ladestand" width="660"></a></td>
  </tr>
  <tr>
    <td align="center" colspan="2"><b>Karte „Batterieplan“</b><br>Preise, Plan, PV und Ladestand fürs Dashboard</td>
  </tr>
</table>

*English summary below.* · [FAQ & empfohlene Einstellungen](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md) · [Änderungen je Version (CHANGELOG)](CHANGELOG.md) · [Forum: Fragen & Erfahrungen](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)

<p align="center"><img src="custom_components/smart_battery_planner/brand/logo.png" alt="Smart Battery Planner" width="400"></p>

<p align="center"><img src="assets/overview.svg" alt="Überblick: Strompreise, PV-Prognose, Stromzähler, Batterie, Wechselrichter und Haushaltsgeräte fließen in den Planer; er lernt den Verbrauch, berechnet den Plan, wendet Regeln an, findet die günstigste Startzeit für Geräte und sichert den Ladestand ab; heraus kommen Steuerung, günstig gestartete Geräte, Ersparnis, Wirkungsgrad, Seitenleiste mit Karten und Sensoren" width="900"></p>

**Inhalt:** [Was sie macht](#was-sie-macht) · [Was du brauchst](#was-du-brauchst) ·
[Installation](#installation) · [Einrichtung](#einrichtung) · [Die ersten Tage](#die-ersten-tage) ·
[Modi und Aktionen](#modi-und-aktionen) · [Seitenleiste](#seitenleiste-batterieplaner) · [Dashboard-Karte](#dashboard-karte) ·
[Strategie](#strategie-optionen) · [Entitäten](#entitäten) · [Haushaltsgeräte](#haushaltsgeräte) · [Großverbraucher](#großverbraucher) · [Mehrere Batterien](#mehrere-batterien--systeme) ·
[EcoFlow & Cloud-Batterien](#ecoflow-und-andere-cloud-batterien) ·
[Wie gerechnet wird](#wie-gerechnet-wird) · [Entfernen](#entfernen) · [Begriffe](#begriffe)

## Was sie macht

- **Plant die nächsten bis zu 48 Stunden** – so weit, wie Strompreise bekannt sind. Geladen wird nur,
  wenn sich das nach Abzug der Speicherverluste wirklich lohnt.
- **Hebt Energie für teure Stunden auf**, z. B. für den Abend, statt die Batterie mittags leer zu fahren.
- **Rechnet die Sonne mit ein:** Füllt die PV-Anlage die Batterie morgen ohnehin, wird heute Nacht
  weniger aus dem Netz geladen. Mehrere Prognosen (z. B. je Modulfläche) werden addiert.
- **Lernt, wie genau die PV-Prognose ist:** Sie wird täglich mit der gemessenen Erzeugung verglichen
  und je Tagesstunde angeglichen – z. B. wenn morgens ein Baum die Module verschattet.
- **Lernt deinen Verbrauch** pro Wochentag und Stunde aus den Daten deines Stromzählers, die Home
  Assistant schon aufzeichnet. Im Urlaub (optional über einen Anwesenheits-Sensor) plant sie nur mit
  der Grundlast und lässt diese Zeit beim Lernen weg ([FAQ](FAQ.md#anwesenheit-und-urlaub)).
- **Steuert die Batterie selbst** (optional) – über Schalter, Leistungsregler oder Modus-Auswahl deiner
  Batterie. Auf Wunsch gibt sie genau so viel ab, wie das Haus gerade braucht (Nulleinspeisung).
  Ohne Steuerung gibt sie Empfehlungen, die du in eigenen Automationen nutzen kannst.
- **Zusätzliche Regeln nach Wunsch:** „immer laden unter x ct“, bei negativen Preisen voll laden,
  „voll laden, wenn günstig“ (bei jedem Netzladen, in den günstigsten Stunden des Tages oder deutlich
  unter dem Durchschnitt), ein Zuschlag auf den erwarteten Verbrauch, Mindest-Preisvorteil – und
  netzdienliches PV-Laden.
- **Zeigt die Ersparnis** in Euro – heute, gesamt und getrennt nach *günstigem Netzladen* und *PV*.
- **Misst den echten Wirkungsgrad** der Batterie automatisch.
- **Eigene Seite in der Seitenleiste:** Übersicht mit Diagramm, Ladestand, Ersparnis und Modus, eine
  Tabelle *Verlauf & Plan* (was die Batterie wann gemacht hat und was sie als Nächstes vorhat – mit
  Begründung), alle Einstellungen nach Themen
  geordnet und eine **Diagnose**, die erklärt, warum (nicht) aus dem Netz geladen wird, und die
  Einrichtung prüft.
- **Eigene Dashboard-Karte** mit Strompreisen, Plan, PV und Ladestand in einem Diagramm – wird
  mitgeliefert und lässt sich in Anzeige und Farben anpassen.
- **Karte „Günstige Zeiten“:** zeigt den Strompreis jetzt und wann Waschen, Spülen oder Trocknen am
  wenigsten kostet – inklusive Sonnenstrom, den die Batterie nicht mehr aufnehmen kann.
- **Startet Waschmaschine, Trockner und Geschirrspüler zur günstigsten Zeit** (optional): Strompreise, Sonne
  und Batterie werden zusammen gerechnet, Verbrauch und Dauer je Programm gelernt. Fertige Blueprints gibt es
  für Miele, Home Connect und alle anderen Geräte – siehe [Haushaltsgeräte](#haushaltsgeräte).
- **Rechnet Wärmepumpe und Wallbox getrennt** (optional): die Wärmepumpe nach der Außentemperatur, das Auto nur,
  wenn es lädt oder das Laden geplant ist. Die Batterie entlädt dabei nicht ins Auto – siehe
  [Großverbraucher](#großverbraucher).
- **Bleibt zuverlässig bei Cloud-Geräten:** Verliert die Batterie die Verbindung, nutzt die
  Integration einen zweiten Sensor oder rechnet den Ladestand aus den Messwerten weiter – siehe
  [EcoFlow und andere Cloud-Batterien](#ecoflow-und-andere-cloud-batterien).
- **Einrichtung per Assistent:** Er fragt, wie deine Anlage aufgebaut ist und welche Geräte du nutzt,
  und füllt danach alle Felder passend vor.

## Was du brauchst

Eine *Entität* ist in Home Assistant ein einzelner Messwert oder Schalter, z. B.
`sensor.batterie_ladestand`. Die Integration verbindet sich nicht selbst mit Geräten, sondern nutzt
Entitäten, die andere Integrationen (z. B. die deines Batterieherstellers) schon bereitstellen.

| | Was | Wofür | Beispiel |
|---|---|---|---|
| **nötig** | Ladestand der Batterie in % | Ausgangspunkt jeder Planung | *Main Battery Level* (EcoFlow), SoC des Wechselrichters |
| **nötig** | Strompreise mit Vorschau | Wann ist Strom billig, wann teuer? | Tibber-Integration, Nord Pool, EPEX Spot, ENTSO-E |
| **nötig** | Eckdaten der Batterie | nutzbare Kapazität (kWh), max. Lade- und Entladeleistung (W) | 2 kWh, 800 W, 800 W |
| empfohlen | Netzleistung am Hauptzähler | Verbrauch lernen | Shelly 3EM, Tibber Pulse, HomeWizard, IR-Lesekopf |
| empfohlen | PV-Prognose (bei PV-Anlage) | Sonne einplanen | Forecast.Solar, Solcast, Open-Meteo Solar Forecast |
| empfohlen | Energiezähler „geladen“ / „entladen“ der Batterie (kWh) | Ersparnis und Wirkungsgrad | *Cumulative Energy Charge/Discharge* |
| optional | Steuer-Entitäten der Batterie | automatische Steuerung | Schalter Netzladen, Ladeleistung, Entladeleistung, Betriebsmodus |
| optional | Vernetzte Haushaltsgeräte | zur günstigsten Zeit starten | Miele, Home Connect (Bosch, Siemens, Neff, Gaggenau) |
| optional | Leistung von Wärmepumpe oder Wallbox (W oder kW) | Verbrauch genauer vorhersagen | Mess-Steckdose, Hersteller-Integration, evcc |
| optional | Wechselrichter-Ausgang, PV-Erzeugung | genauerer Verbrauch, PV durchreichen | Mess-Steckdose, *Solar Watts* |

Dazu Home Assistant mit **HACS** (Community-Store für Erweiterungen, siehe [hacs.xyz](https://hacs.xyz)).

> **Tipp:** Die Preisquelle zuerst als eigene Integration einrichten (z. B. Tibber unter
> *Einstellungen → Geräte & Dienste*), die PV-Prognose im **Energie-Dashboard** von Home Assistant.
> Dann findet der Assistent beides automatisch.

## Installation

1. In Home Assistant **HACS** öffnen (ab Home Assistant 2026.11: *Einstellungen → Marketplace*).
2. „Smart Battery Planner“ suchen, herunterladen und **Home Assistant neu starten**.
3. *Einstellungen → Geräte & Dienste → Integration hinzufügen →* „Smart Battery Planner“.

Auch nach jedem Update Home Assistant neu starten.

## Einrichtung

**0. Deine Anlage** – Der Assistent fragt zuerst, wie deine Anlage aufgebaut ist:

| Frage | Wofür |
|---|---|
| **Wie ist die Batterie angeschlossen?** – Powerstation mit Mikro-Wechselrichter, Hybrid-Wechselrichter, Batterie mit eigenem Wechselrichter, nur Empfehlungen | passende Voreinstellungen, z. B. Nulleinspeisung und zweiter Ladestand-Sensor bei einer Powerstation; bei „nur Empfehlungen“ bleibt die Steuerung leer |
| **Integration der Batterie / des Wechselrichters / des Stromzählers** – zur Auswahl stehen die Integrationen deines Home Assistant | Vorschläge kommen nur von diesen Geräten |
| **Mess-Steckdose vor der Batterie** | daraus Schalter Netzladen, AC-Ladeleistung und aus dem Netz geladene Energie |
| **Mess-Steckdose am Wechselrichter** | daraus die Wechselrichter-Ausgangsleistung |

Alle Fragen sind optional. Danach sucht die Integration passende Entitäten – anhand von Gerätetyp,
Einheit und Namen – und füllt alle Felder vor. Du prüfst die Vorschläge und ergänzt, was fehlt. Jedes
Feld zeigt die erwartete Einheit und ein Beispiel. Selten benötigte Einstellungen liegen im
eingeklappten Abschnitt **„Erweitert“** und starten mit sinnvollen Werten.

**1. Batterie** – Ladestand-Sensor, nutzbare Kapazität, maximale Lade- und Entladeleistung.
Die *nutzbare* Kapazität ist die Energie, die du wirklich entnehmen kannst (steht im Datenblatt).
Unter „Erweitert“: minimaler und maximaler Ladestand, Wirkungsgrad, zweiter Ladestand-Sensor für
Geräte mit Verbindungsabbrüchen.

**2. Strompreis** – Tibber, Nord Pool oder ein beliebiger Preis-Sensor mit Vorschau in den Attributen.
Bei reinen Börsenpreisen (Nord Pool, EPEX Spot) unter „Erweitert“ Netzentgelte/Zusatzkosten und
Mehrwertsteuer eintragen, damit die Preise deinem Tarif entsprechen. Tibber liefert bereits
Endkundenpreise.

**3. Batterie-Steuerung** – leer lassen, wenn die Integration nur planen und empfehlen soll.
Für automatische Steuerung die Entitäten deiner Batterie eintragen:

- *Schalter Netzladen* oder *Ladeleistung Netzladen* – damit die Batterie aus dem Netz lädt.
- *Entladeleistung* – wie viel die Batterie ins Haus abgibt.
- *Modus-Auswahl* – ein Betriebsmodus der Batterie (z. B. „Eigenverbrauch“, „Zwangsladen“). Danach
  ordnest du jeder Aktion die passende Option zu.

Welche Entitäten bei verbreiteten Geräten passen, steht in der
**[FAQ](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md#empfohlene-einstellungen)**.

**4. Messung & Prognose** – Netzleistung (positiv = Bezug, negativ = Einspeisung),
Wechselrichter-Ausgang, PV-Erzeugung, Energiezähler der Batterie und PV-Prognose.

Die Regeln unter **Strategie** starten mit Standardwerten und lassen sich später einstellen.

### Typische Installation – wo trage ich was ein?

Das Schaubild zeigt eine verbreitete Installation: Batterie und Wechselrichter hängen an
Mess-Steckdosen, am Hauptzähler misst ein Leistungsmesser. Jede Nummer steht für ein Gerät; rechts
steht, welche Werte es liefert und in welches Feld sie gehören. Hast du nicht alle Geräte, trägst du
einfach ein, was vorhanden ist.

<p align="center"><img src="assets/setup.svg" alt="Typische Installation: 1 Hauptzähler liefert die Netzleistung; 2 Mess-Steckdose vor der Batterie liefert Schalter Netzladen, AC-Ladeleistung und aus dem Netz geladene Energie; 3 Mess-Steckdose am Wechselrichter liefert die Wechselrichter-Ausgangsleistung; 4 Batterie liefert Ladestand, Energiezähler und Ladeleistung; 5 Wechselrichter liefert PV-Erzeugung, Entladeleistung, Modus-Auswahl und zweiten Ladestand; 6 Stromtarif liefert die Preisquelle; 7 PV-Prognose" width="900"></p>

**Später ändern:** *Einstellungen → Geräte & Dienste → Smart Batterieplaner → Konfigurieren* öffnet
ein Menü mit allen Bereichen. Bereich wählen, anpassen, im Menü **Speichern** wählen. Unter
**Anlage & Assistent** lassen sich die Fragen zur Anlage erneut beantworten; die neu erkannten Werte
prüfst du in den Bereichen und speicherst sie dann.

<details>
<summary>Alle Felder im Überblick</summary>

| Bereich | sichtbar | unter „Erweitert“ |
|---|---|---|
| **Batterie** | Ladestand-Sensor, nutzbare Kapazität, max. Lade- und Entladeleistung | min./max. Ladestand, Wirkungsgrad, gemessenen Wirkungsgrad verwenden, zweiter Ladestand-Sensor, Ladestand bei Ausfällen schätzen |
| **Strompreis** | Preisquelle: Tibber, Nord Pool oder Sensor mit Preisprognose-Attributen | Zusatzkosten und MwSt. (für reine Börsenpreise), Einspeisevergütung |
| **Steuerung** | Schalter und Leistung fürs Netzladen, Entladeleistung, Modus-Auswahl | Schalter Entladen, feste Leistung oder Nulleinspeisung, Mindestabstand zwischen Änderungen |
| **Messung & Prognose** | Netzleistung, Wechselrichter-Ausgang, PV-Erzeugung, Energiezähler geladen/entladen, PV-Prognose (eine oder mehrere), Anwesenheit | Einspeiseleistung, AC-Ladeleistung, Batterieleistung (Hybrid-Wechselrichter), Netz-Energiezähler, Faktor PV-Prognose, PV-Prognose automatisch anpassen, PV-Hinweis ab Abweichung pro Tag, Grundlast, Lernzeitraum, Anteil am Hausverbrauch, Zustände für lange Abwesenheit, Mindestdauer der Abwesenheit, Rückkehr |
| **Strategie** | Immer laden unter, Bei negativen Preisen voll laden, Netzdienliches PV-Laden | Mindest-Preisvorteil; Abschnitt „Netzdienliches Laden“: Netzsignal, Signal-Sensor, Reserve |

</details>

## Die ersten Tage

1. **Mit „Nur empfehlen“ starten:** Den Modus der Integration (`select.*_modus`) auf *Nur empfehlen*
   stellen. Die Integration plant dann, schaltet aber nichts. Auf der Dashboard-Karte siehst du, was
   sie tun würde.
2. **Plan beobachten:** Passt die geplante Ladezeit zu den günstigen Preisen? Stimmt der Ladestand?
   Neue Preise für den Folgetag kommen meist am frühen Nachmittag (bei Tibber ab ca. 13 Uhr), dann
   reicht der Plan bis zum Ende des Folgetags.
3. **Auf „Automatisch“ stellen**, wenn alles stimmig aussieht. Ab dann setzt die Integration den Plan um.

Was du dabei erwarten kannst:

- **Verbrauch:** Die Integration liest den Verlauf deines Stromzählers der letzten 28 Tage aus der
  Home-Assistant-Statistik. Zeichnet Home Assistant den Zähler schon länger auf, ist die Prognose sofort
  da; ab zwei Wochen Daten unterscheidet sie auch nach Wochentagen. Bis dahin rechnet sie mit der
  Grundlast (Standard 300 W).
- **Wirkungsgrad:** Der erste Messwert entsteht, sobald die Batterie einen Ladestand wieder erreicht und
  dazwischen mindestens die halbe Kapazität geladen und entladen hat – meist nach ein bis zwei vollen
  Zyklen. Mit Mess-Steckdosen misst die Integration an der Steckdose statt an den Zählern der Batterie
  ([FAQ](FAQ.md#ersparnis-bleibt-bei-0-oder-der-wirkungsgrad-fehlt)). Bis dahin gilt der eingetragene
  Wert (Standard 85 %).
- **Ersparnis:** zählt ab der Einrichtung, sobald Energie aus der Batterie kommt.

## Modi und Aktionen

Mit dem **Modus** (`select.*_modus`) bestimmst du, was die Integration darf:

| Modus | Was passiert |
|---|---|
| **Automatisch** | Der Plan wird umgesetzt: laden, halten, entladen – zu den berechneten Zeiten. |
| **Nur empfehlen** | Der Plan wird berechnet und angezeigt, geschaltet wird nichts. |
| **Eigenverbrauch (kein Netzladen)** | Die Batterie lädt nur mit PV und versorgt das Haus – wie ohne Integration. |
| **Jetzt laden** | Sofort aus dem Netz laden, bis der maximale Ladestand erreicht ist. |
| **Ladung halten** | Die gespeicherte Energie bleibt in der Batterie, PV lädt weiter. |
| **Einmal günstig voll laden** | Lädt einmal im günstigsten Zeitfenster der nächsten 24 Stunden bis zum maximalen Ladestand – das Fenster ist so lang, wie Ladestand, Kapazität und Ladeleistung es brauchen. Danach geht es von selbst zurück auf *Automatisch*. |

Der Plan besteht aus **Aktionen** je Viertelstunde (Sensor `sensor.*_aktion`):

| Aktion | Bedeutung |
|---|---|
| **Aus Netz laden** | Die Batterie lädt aus dem Netz, weil der Strom jetzt günstig ist. |
| **Halten** | Die Batterie gibt nichts ab und spart ihre Energie für teurere Stunden auf. PV-Strom geht weiter ins Haus, Überschuss lädt die Batterie. |
| **Entladen** | Die Batterie versorgt das Haus. |
| **PV einspeisen** | Nur mit netzdienlichem Laden: PV-Strom geht zuerst ins Netz, die Batterie wird später geladen. |

## Seitenleiste „Batterieplaner“

Nach der Einrichtung erscheint in der Seitenleiste von Home Assistant der Eintrag **Batterieplaner** (bei englischer Sprache *Battery planner*)
(für Administratoren). Hast du mehrere Instanzen, wählst du sie oben rechts aus.

- **Übersicht:** Aktion, Modus (direkt umschaltbar), Ladestand mit Quelle, Preis jetzt, Kosten der
  gespeicherten Energie (pro entnommener kWh, mit Verlusten), Ersparnis heute und gesamt, gemessener Wirkungsgrad
  und Treffsicherheit der PV-Prognose (beide mit Fortschritt, solange noch gemessen wird) – darunter die Dashboard-Karte mit Plan, Verlauf, den Kosten der
  gespeicherten Energie und – schraffiert im grauen Vergangenheitsbereich – wann heute geladen, entladen
  oder eingespeist wurde.
- **Verlauf & Plan:** eine Liste aller Abschnitte mit gleicher Aktion – Beginn, Ende, Dauer, Aktion,
  Ladestand von → bis, aus dem Netz und aus PV geladene sowie entladene Energie, Ø Strompreis und
  Ersparnis, mit Summenzeilen. Vergangenes stammt aus dem Verlauf von Home Assistant (Standard:
  10 Tage), Kommendes aus dem aktuellen Plan: geplante Zeilen tragen ein Uhr-Symbol, sind farbig
  hinterlegt und durch die Linie *Jetzt* getrennt; darunter steht jeweils der **Grund**, z. B.
  „Günstig laden für die teuren Stunden ab 18:00“. Zeitraum *Letzte 30 Tage*, *Letzte 7 Tage*,
  *Gestern*, *Heute*, *Morgen*, *Nächste 2 Tage* oder ein eigener *Zeitraum* (von–bis); filtern
  nach *Vergangenheit* / *Planung*, nach Aktion oder *Nur mit Energiefluss*, sortieren per Klick auf
  jede Spalte. Die Spalte *Ladeleistung* (mittlere Leistung beim Netzladen) lässt sich mit *Ladeleistung
  zeigen* ausblenden. Aufweckversuche erscheinen als eigene Zeilen, ebenso geplante, laufende und
  fertige Läufe der [Haushaltsgeräte](#haushaltsgeräte) mit Programm und Verbrauch sowie laufendes und geplantes
  Laden des Autos.
- **Bilanz:** Was bringt die Batterie? Deine Stromkosten *ohne Batterie*, mit einer *Batterie ohne
  Planung* (speichert nur Sonnenstrom), mit einer *festen Regel* (günstigste 10 % laden, 30 % halten)
  und *mit Planung* – gemessen am Stromzähler, mit denselben Preisen nachgerechnet; daraus der
  *Vorteil der Planung*. Darunter je Monat: aus dem Netz und aus PV
  geladen, entladen, ins Netz eingespeist, Ersparnis (davon Netzladen und PV) und Vorteil der Planung –
  aus der Langzeitstatistik, ohne Wartezeit. Der Vergleich braucht die *AC-Ladeleistung der Batterie*
  und die *Wechselrichter-Ausgangsleistung* ([FAQ](FAQ.md#wie-viel-bringt-die-planung-wirklich)).
- **Geräte:** deine [Haushaltsgeräte](#haushaltsgeräte) mit Status, laufendem oder geplantem Start,
  erwartetem Verbrauch und Dauer des nächsten Laufs und den gelernten Werten je Programm. Von hier geht es
  zu *Gerät hinzufügen* und zu den Blueprints, die deine Geräte starten. Darunter stehen die
  [Großverbraucher](#großverbraucher) mit Leistung und erwartetem Verbrauch der nächsten 24 Stunden.
- **Einstellungen:** alle Felder der Konfiguration, nach Themen geordnet – *Batterie*, *Laden aus dem
  Netz*, *Entladen & Wechselrichter*, *Betriebsmodus von Batterie oder Wechselrichter*, *Stromzähler & Verbrauch*,
  *PV & Prognose*, *Strompreis* und *Strategie* (jede Regel als eigener einklappbarer Block) – mit
  denselben Erklärungen und Prüfungen wie unter *Konfigurieren*. Jeder Bereich wird einzeln gespeichert; die Integration lädt danach mit den neuen
  Einstellungen.
- **Diagnose:** beantwortet „Warum lädt sie heute Nacht nicht?“ mit den Zahlen des aktuellen Plans
  (günstigster Preis, was eine kWh aus der Batterie dann kostet, erwarteter Verbrauch in den teuren
  Stunden) und prüft die Einrichtung: Liefern alle Sensoren Werte? Reicht ihr gespeicherter Verlauf für
  das Lernen? Wirkt der gelernte Verbrauch plausibel? Passen die Leistungssensoren eines
  Hybrid-Wechselrichters zusammen? Dazu Wirkungsgrad, gespeicherte Energie,
  Ersparnis und PV-Prognose – jeweils mit einem Hinweis, was du ändern kannst. Dort lassen sich auch
  Ersparnis, Wirkungsgrad-Messung und PV-Prognose-Abgleich neu beginnen. Für Fragen im Forum gibt es
  unten die **Diagnose-Datei** zum Herunterladen ([FAQ](FAQ.md#wo-finde-ich-die-diagnose-datei)).
- **Anlage geändert?** Hast du ein Gerät getauscht, eine Mess-Steckdose ergänzt oder eine Integration
  neu eingerichtet, lässt du die Felder vom Assistenten neu vorbelegen: *Assistent öffnen →
  Konfigurieren → Anlage & Assistent*. Er schlägt dann nur Entitäten der Geräte vor, die du angibst.

<p align="center"><img src="assets/panel-diagnose.png" alt="Diagnose in der Seitenleiste: Erklärung, warum nicht aus dem Netz geladen wird, sowie Prüfungen zu Ladestand, Preisen, Sensoren, gelerntem Verbrauch, Wirkungsgrad, gespeicherter Energie, Verlauf und PV-Prognose" width="720"></p>

<p align="center"><img src="assets/panel-appliances.png" alt="Geräte in der Seitenleiste: Geschirrspüler mit geplantem Start und gelerntem Verbrauch je Programm, laufende Waschmaschine und Trockner, der danach voraussichtlich läuft, darunter Links zu den Blueprints sowie Wärmepumpe und Wallbox mit Leistung und erwartetem Verbrauch" width="720"></p>

<p align="center"><img src="assets/panel-history.png" alt="Verlauf und Planung in der Seitenleiste: Tabelle mit Beginn, Ende, Dauer, Aktion, Ladestand, Energie, Durchschnittspreis und Ersparnis; vergangene Zeilen oben, darunter nach der Linie Jetzt die geplanten Zeilen mit Begründung; darüber Filter für Zeitraum, Vergangenheit/Planung und Aktionen" width="720"></p>

<p align="center"><img src="assets/panel-preview.png" alt="Seitenleiste Batterieplaner: Kacheln mit Aktion, Modus, Ladestand, Preis, Kosten der gespeicherten Energie, Ersparnis, Wirkungsgrad und PV-Prognose, darunter das Diagramm mit Preisen, Plan, PV, Ladestand, Kosten der gespeicherten Energie und schraffiert den heutigen Aktionen" width="720"></p>

## Dashboard-Karte

Die Karte wird mit der Integration installiert. Im Dashboard *Bearbeiten → Karte hinzufügen →*
„Batterieplan (Smart Battery Planner)“ wählen und den Sensor **„Aktion“** deiner Instanz auswählen.

<p align="center"><img src="assets/card-preview.png" alt="Karte Batterieplan" width="720"></p>

- **Strompreise** als Flächen vom heutigen Tag bis zum Ende der bekannten Preise. Vergangene Preise
  sind blass; in der Zukunft zeigt die Farbe die **geplante Aktion**.
- **PV:** Prognose als orange Kurve, heutige Ist-Erzeugung als grüne Fläche.
- **Ladestand:** heutiger Verlauf durchgezogen, Plan gestrichelt. Der Verlauf zeigt den Ladestand, mit
  dem die Integration plant – auch wenn die Batterie zwischendurch keine Verbindung hat.
- **Kennzahlen:** aktuelle Aktion, nächstes Netzladen mit Ziel-Ladestand, Ø Ladepreis.
- **Zuschaltbar:** eine eigene Achse für den Ladestand in % und die **Kosten der gespeicherten
  Energie** als Linie auf der Preisachse – heute aus dem Verlauf des Sensors, in der Zukunft aus dem
  Plan. So siehst du, was eine kWh in der Batterie gekostet hat, und kannst sie direkt mit dem
  Strompreis vergleichen.
- Antippen oder Überfahren zeigt die Details je Viertelstunde; fehlt ein Ladestand-Wert, steht dort
  „Wert fehlt“.

**Anpassen:** Im Karteneditor legst du unter **„Anzeige“** fest, welche Elemente erscheinen, und unter
**„Farben“** die Farbe jedes Elements. Ausgeblendete Aktionen erscheinen als normale Preisfläche. Ohne
Änderung bleibt alles wie oben gezeigt. Für **E-Ink-Displays** gibt es *Schwarz-Weiß*: Die Aktionen
erscheinen dann als Muster (Laden schwarz, Entladen schraffiert, Einspeisen gepunktet), die Linien
unterscheiden sich durch ihr Strichmuster. Dieselben Optionen gehen auch per YAML:

```yaml
type: custom:smart-battery-planner-card
entity: sensor.smart_battery_planner_aktion   # Aktions-Sensor deiner Instanz
title: Balkonspeicher                         # optional
hours: 24                                     # optional: nur die nächsten x Stunden
show_history: true          # heutigen Verlauf (Ist-Werte)
show_load: false            # Verbrauchsprognose
show_charge: true           # Aktion „Aus Netz laden“
show_discharge: true        # Aktion „Entladen“
show_feed_in: true          # Aktion „PV einspeisen“
show_pv_forecast: true
show_pv_actual: true
show_soc: true              # Ladestand (Verlauf und Plan)
show_kpis: true             # Kennzahlen über dem Diagramm
show_soc_axis: false        # eigene Achse für den Ladestand (%)
show_stored_cost: false     # Kosten der gespeicherten Energie (ct/kWh, Plan)
show_past_actions: false    # heutige Aktionen im Vergangenheitsbereich, schraffiert
monochrome: false           # Schwarz-Weiß für E-Ink-Displays (Farben werden dann ignoriert)
colors:                     # optional, jede Farbe einzeln: "#rrggbb" oder [r, g, b]
  price: "#90caf9"
  charge: "#1e88e5"
  discharge: "#fb8c00"
  feed_in: "#26a69a"
  past: "#b0bec5"
  pv_forecast: "#f57c00"
  pv_actual: "#43a047"
  soc: "#7e57c2"
  load: "#78909c"
  stored_cost: "#d81b60"
```

Bei mehreren Batterien eine Karte pro Instanz anlegen.

### Karte „Günstige Zeiten“

Für die Frage „Wasche ich jetzt oder warte ich besser?“: *Karte hinzufügen →* „Günstige Zeiten (Smart Battery
Planner)“ und wieder den Sensor **„Aktion“** wählen.

<p align="center"><img src="assets/price-card-preview.png" alt="Karte Günstige Zeiten: Strompreis jetzt 25,2 ct (mittel), Empfehlung Besser warten ab 12:00 mit Sonnenstrom, farbiges Preisband mit den drei besten Zeitfenstern, Auswahl 1 h, 2 h, 3 h und die Liste der günstigsten Zeiten" width="420"></p>

- **Preis jetzt** mit Einordnung *günstig*, *mittel* oder *teuer* im Vergleich zu den nächsten 24 Stunden.
- **Empfehlung:** *Jetzt ist ein guter Zeitpunkt* – oder *Besser warten* mit Startzeit, Preis und
  ungefährer Ersparnis.
- **Preisband** von jetzt bis zum Ende der bekannten Preise (grün = günstig, rot = teuer) mit den
  besten Zeitfenstern.
- **Laufzeit wählen** (z. B. 1 h, 2 h, 3 h) – die Karte sucht Zeitfenster, die für die ganze Laufzeit
  günstig sind, nicht nur für eine Viertelstunde. Bei fast gleichem Preis kommt das frühere Fenster
  zuerst: Wegen 0,2 ct wartet niemand bis morgen.
  Die Karte merkt sich die zuletzt gewählte Laufzeit. Mit *Vorausgewählte Laufzeit* startet sie
  stattdessen immer mit derselben, praktisch für Wandtablets und E-Ink-Displays.
- **☀ Sonnenstrom:** Würde laut Plan PV-Strom ins Netz gehen, weil die Batterie ihn nicht aufnehmen
  kann, zählt er mit deiner Einspeisevergütung – so viel kostet er dich tatsächlich. PV-Strom, der
  sonst in die Batterie ginge, zählt dagegen zum normalen Preis, denn er fehlt dir später.
- **🔋** markiert Zeiten, in denen die Batterie selbst aus dem Netz lädt – dort ist Strom ohnehin günstig.
- **Schwarz-Weiß für E-Ink-Displays:** Mit der Option *Schwarz-Weiß* kommt die Karte ohne Farben und
  Grautöne aus. Das Preisband zeigt günstig weiß, mittel schraffiert und teuer schwarz, statt 🔋 steht ↯.
- **Anpassen für Wand- und E-Ink-Displays:** *Schriftgröße* und *Größe des aktuellen Preises* in Prozent
  machen die Karte aus der Entfernung lesbar. Ohne Touch blendest du die Laufzeit-Knöpfe aus und legst
  die Laufzeit über *Vorausgewählte Laufzeit* fest. Zeitstrahl und Symbol-Erklärung lassen sich
  ebenfalls ausblenden.

```yaml
type: custom:smart-battery-planner-price-card
entity: sensor.smart_battery_planner_aktion   # Aktions-Sensor deiner Instanz
title: Wann waschen?        # optional
durations: 1, 2, 3          # Laufzeiten zur Auswahl in Stunden
default_hours: 2            # optional: vorausgewählte Laufzeit (sonst die zuletzt gewählte)
power: 1                    # Leistung des Geräts in kW (für Sonnenstrom und Ersparnis)
count: 3                    # Anzahl Zeitfenster (1–5)
monochrome: false           # Schwarz-Weiß für E-Ink-Displays
font_size: 100              # Schriftgröße in % (z. B. 140 für E-Ink-Displays)
price_size: 100             # Größe des aktuellen Preises in %
hide_durations: false       # Laufzeit-Knöpfe ausblenden (Displays ohne Touch)
hide_timeline: false        # Zeitstrahl (Preisband) ausblenden
hide_legend: false          # Erklärung der Symbole ausblenden
```

### Karte „Geplante Geräte“

Wann startet die Spülmaschine, und wann lädt das Auto? *Karte hinzufügen →* „Geplante Geräte (Smart Battery Planner)“
und den Sensor **„Aktion“** wählen.

<p align="center"><img src="assets/devices-card-preview.png" alt="Karte Geplante Geräte: oben das farbige Preisband, darunter je Gerät eine Zeile mit Start, Ende, Verbrauch und Kosten und einem Balken auf demselben Zeitstrahl" width="420"></p>

- **Eine Zeile je Gerät** mit Start und Ende, Programm, Verbrauch und ungefähren Kosten zum Strompreis dieser Zeit.
- **Preisband** (grün = günstig, rot = teuer) mit einem Balken je Gerät darunter: So siehst du, ob es in der günstigen
  Zeit läuft. Schraffierte Balken sind voraussichtliche Läufe, zum Beispiel der Trockner nach der Waschmaschine.
- **Geräte auswählen:** Ohne Auswahl erscheint alles, was läuft oder geplant ist. Ausgewählte Geräte stehen immer da,
  auch mit „nicht geplant“.

```yaml
type: custom:smart-battery-planner-devices-card
entity: sensor.smart_battery_planner_aktion   # Aktions-Sensor deiner Instanz
title: Geplante Geräte      # optional
devices:                    # optional: nur diese Geräte (Name)
  - Geschirrspüler
hide_timeline: false        # Zeitstrahl (Preisband und Balken) ausblenden
monochrome: false           # Schwarz-Weiß für E-Ink-Displays
```

### Karte „Energiefluss“

Statt einzelner Anzeigen für Ladestand, Netzbezug und Strompreis zeigt diese Karte auf einen Blick, was
gerade passiert: *Karte hinzufügen →* „Energiefluss (Smart Battery Planner)“ und den Sensor
**„Aktion“** wählen.

<p align="center"><img src="assets/flow-card-preview.png" alt="Karte Energiefluss: oben „Hält die Ladung“, vor hellem Himmel das Haus mit 180 W Verbrauch und einem Ring zu einem Drittel gelb und zwei Dritteln blau; PV liefert 390 W, davon 60 W ins Haus und 330 W auf einem Bogen direkt in die Batterie, das Netz 120 W ins Haus; darunter „Haus versorgt aus: PV 33 % · Netz 67 %“, Preis jetzt, Ladestand, Ersparnis heute, der nächste Schritt und das günstigste Zeitfenster für 2 Stunden" width="420"></p>

- **Oben**, was der Batterieplaner gerade macht – z. B. *Lädt aus dem Netz* oder *Versorgt das Haus*,
  dazu der Modus, wenn er nicht auf *Automatisch* steht.
- **In der Mitte** das Haus mit seinem Verbrauch, darum PV, Netz und Batterie als farbige Kreise mit
  Leistung und Zustand – z. B. „1,80 kW · Bezug“ oder „330 W · 52 % · lädt“. Leuchtende Punkte
  wandern in Flussrichtung, umso schneller, je mehr Strom fließt – auch auf direktem Weg, ohne Umweg
  über das Haus: PV oder Netz laden die Batterie, PV oder Batterie speisen ins Netz ein. An der
  Batterie steht, ob sie lädt, liefert oder *hält*.
- **Haus versorgt aus:** Der Ring um das Haus ist nach Herkunft eingefärbt; darunter steht, welcher
  Anteil des Verbrauchs gerade von PV, Batterie und Netz kommt.
- **Himmel im Hintergrund:** tagsüber hell, nachts dunkel mit Mond und Sternen (nach der Sonne in
  Home Assistant); abschaltbar.
- **Unten** Preis jetzt (günstig, mittel, teuer), Ladestand, Ersparnis heute, was als Nächstes
  geplant ist, und das **günstigste Zeitfenster** für ein Gerät – gerechnet wie in der Karte
  „Günstige Zeiten“, z. B. „Sa., 05:15–07:15 · rund 18,3 ct“ (Laufzeit einstellbar, Standard 2 h).

Die Karte liest die Leistungssensoren aus den Einstellungen der Integration (Netzleistung,
Wechselrichter-Ausgangsleistung, AC-Ladeleistung der Batterie, PV-Erzeugung) live – ohne eigene
Einrichtung. Fehlt ein Sensor, lässt sie den passenden Teil weg. Auch hier gibt es *Schwarz-Weiß* für
E-Ink-Displays (Pfeile statt Farben, ohne Bewegung und Hintergrund) und eine *Schriftgröße*.

```yaml
type: custom:smart-battery-planner-flow-card
entity: sensor.smart_battery_planner_aktion   # Aktions-Sensor deiner Instanz
title: Strom jetzt          # optional
monochrome: false           # Schwarz-Weiß für E-Ink-Displays
font_size: 100              # Schriftgröße in %
hide_background: false      # Himmel im Hintergrund ausblenden
hide_share: false           # Anteile „Haus versorgt aus“ ausblenden
window_hours: 2             # Laufzeit für das günstigste Zeitfenster in Stunden
hide_details: false         # Preis, Ladestand, nächsten Schritt und Zeitfenster ausblenden
```

<details>
<summary>Weitere Dashboard-Elemente (Modus, Ersparnis pro Monat)</summary>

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

</details>

## Strategie-Optionen

Der Planer sucht immer den Plan mit den geringsten Stromkosten. Unter *Konfigurieren → Strategie*
kommen auf Wunsch feste Regeln dazu:

| Option | Wirkung | Standard |
|---|---|---|
| **Mindest-Preisvorteil** | So viel muss eine gespeicherte kWh (nach Verlusten) mindestens sparen, damit geladen wird. Deckt den Verschleiß der Batterie ab und verhindert Ladezyklen für ein paar Zehntel Cent. | 1 ct/kWh |
| **Immer laden unter** | Bei Preisen bis zu dieser Schwelle wird die Batterie voll geladen – in den günstigsten Viertelstunden dieser Phase. Leer = aus. | aus |
| **Bei negativen Preisen voll laden** | Wie oben für Preise unter 0 ct/kWh, bevorzugt in den negativsten Viertelstunden. | an |
| **Voll laden, wenn günstig** | Füllt die Batterie zusätzlich bis zum maximalen Ladestand: *Wenn laden, dann voll* – jedes geplante Netzladen endet mit voller Batterie; *Günstigste Stunden des Tages* – in den günstigsten x Stunden jedes Tages (Standard 3 h); *Deutlich unter Durchschnitt* – wenn der Preis mindestens x % unter dem Durchschnitt der nächsten 24 Stunden liegt (Standard 20 %). Geladen wird jeweils in den günstigsten Abschnitten. | aus |
| **Zuschlag auf den Verbrauch** | Der Plan rechnet mit so viel mehr Verbrauch als gelernt und lädt entsprechend mehr – eine Reserve, falls der Verbrauch höher ausfällt. Die Verbrauchsprognose selbst bleibt unverändert. | 0 % |
| **Regelmäßig voll laden** | Alle so viele Tage einmal bis zum maximalen Ladestand laden – im günstigsten Zeitfenster oder mit Sonne. LFP-Batterien gleichen ihre Ladestandsanzeige nur nahe 100 % ab. Eine volle Ladung im Alltag zählt mit; die *Diagnose* zeigt, wann zuletzt voll und wann die nächste fällig ist. | 0 (aus) |
| **Gemessenen Wirkungsgrad verwenden** (Bereich Batterie) | Aus: Es gilt immer dein eingetragener Wert, der gemessene wird nur angezeigt. | an |

> **Tipp:** Endkundenpreise inklusive Netzentgelten (z. B. Tibber) werden selten negativ, auch wenn der
> Börsenpreis es ist. Für „besonders günstig“ eignet sich die Schwelle *Immer laden unter*.

### Netzdienliches PV-Laden

Füllt die Sonne die Batterie ohnehin, ist es für dich egal, *wann* sie geladen wird – für das Stromnetz
aber nicht. Mit dieser Option geht PV-Strom **zuerst ins Netz, wenn er dort gebraucht wird**, und die
Batterie lädt in den Stunden, in denen ohnehin viel Strom im Netz ist (oft die Mittagsspitze).

Woran das erkannt wird, legt das **Netzsignal** fest:

- **Börsenpreis (Standard):** Niedrige Preise zeigen ein Überangebot an Strom, hohe Preise Knappheit.
  Die Batterie lädt in den günstigsten Sonnenstunden, in den teureren wird eingespeist.
- **Eigene PV-Spitze:** Die Batterie nimmt die Stunden mit dem größten eigenen Überschuss auf – das
  entlastet vor allem das Ortsnetz.
- **Eigener Sensor:** z. B. eine Netzampel oder ein Grünstromindex mit Prognose in den Attributen.

**Damit die Batterie trotzdem voll wird:** Früh eingespeist wird nur, wenn die PV-Prognose bis zum
Abend die nötige Energie **plus Reserve** (Standard 30 %) abdeckt. Alle 5 Minuten wird mit dem echten
Ladestand neu gerechnet; scheint die Sonne weniger als vorhergesagt, lädt die Batterie sofort.

**Benötigt:** PV-Prognose, PV-Erzeugungssensor und eine steuerbare Entladeleistung.

## Entitäten

| Entität | Bedeutung |
|---|---|
| `select.*_modus` | Betriebsmodus, siehe [Modi und Aktionen](#modi-und-aktionen) |
| `sensor.*_aktion` | Aktuelle Aktion; trägt den Plan für Karte und Automationen |
| `binary_sensor.*_aus_netz_laden` | „an“, solange aus dem Netz geladen werden soll – für eigene Automationen |
| `binary_sensor.*_entladen_erlaubt` | „an“, solange die Batterie das Haus versorgen darf |
| `sensor.*_nachstes_netzladen` | Beginn des nächsten geplanten Netzladens |
| `sensor.*_ladestand_planung` | Ladestand, mit dem die Integration plant – vom Ladestand-Sensor, vom zweiten Sensor oder geschätzt (Attribut `source`) |
| `sensor.*_ziel_ladestand` | Geplanter Ladestand am Ende des nächsten Ladeblocks |
| `sensor.*_lade_schwellenpreis` | Bis zu diesem Preis lohnt sich Laden gerade – standardmäßig aus (siehe [FAQ](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md#was-bedeutet-der-lade-schwellenpreis)) |
| `sensor.*_aktueller_preis` | Strompreis jetzt |
| `sensor.*_kosten_gespeicherte_energie` | Was die Energie in der Batterie im Schnitt gekostet hat |
| `sensor.*_ersparnis_gesamt`, `*_heute` | Ersparnis gesamt (seit Einrichtung oder letztem Zurücksetzen, Attribut `last_reset`) und heute |
| `button.*_ersparnis_zurucksetzen` | Ersparnis ab jetzt neu zählen (z. B. nach einer geänderten Einrichtung) |
| `button.*_wirkungsgrad_neu_messen`, `*_pv_prognose_neu_abgleichen` | Wirkungsgrad-Messung bzw. PV-Prognose-Abgleich neu beginnen – passiert auch automatisch, wenn du die zugehörigen Sensoren änderst |
| `sensor.*_ersparnis_durch_gunstiges_laden`, `*_durch_pv` | Ersparnis nach Herkunft der Energie |
| `sensor.*_erwartete_ersparnis_plan` | Was der aktuelle Plan gegenüber „ohne Batterie“ spart |
| `sensor.*_gemessener_wirkungsgrad`, `*_wirkungsgrad_fur_planung` | Gemessener und verwendeter Wirkungsgrad (der zweite standardmäßig aus) |
| `sensor.*_verbrauchsprognose_24_h`, `*_pv_prognose_24_h` | Grundlage der Planung (die Verbrauchsprognose standardmäßig aus) |
| `sensor.*_pv_prognose_treffsicherheit` | Gemessene PV-Energie in % der Prognose (letzte Wochen); Attribute: gesammelte Tage, ob die Anpassung aktiv ist, Korrektur je Tagesstunde |

Der Teil `*` ist der Name deiner Instanz, z. B. `smart_battery_planner`. Sensoren, die standardmäßig aus
sind, schaltest du bei Bedarf unter *Einstellungen → Geräte & Dienste → Smart Batterieplaner →*
Sensor anklicken → Zahnrad → **Aktiviert** ein (gilt für neue Einrichtungen; vorhandene
Sensoren bleiben, wie sie sind).

## Haushaltsgeräte

Optional: Für Waschmaschine, Trockner oder Geschirrspüler findet die Integration die **günstigste
Startzeit** und rechnet den Lauf in den Batterieplan ein. Strompreise, PV-Prognose und Batterie werden
dabei zusammen gerechnet – ein Lauf mit Sonne oder mit billig geladener Batterie kann günstiger sein als
der mit dem niedrigsten Strompreis. Gestartet wird das Gerät von einer Automation – dafür gibt es fertige
Blueprints (unten).

**Gerät anlegen:** *Einstellungen → Geräte & Dienste → Smart Battery Planner → Gerät hinzufügen* und das
Gerät auswählen. Bei Miele und Home Connect erkennt die Integration die passenden Sensoren selbst, bei
anderen wählst du sie aus.

| Feld | Bedeutung |
|---|---|
| **Verbrauch pro Lauf** / **Dauer pro Lauf** | Gelten bis zum ersten gemessenen Lauf. Meldet das Gerät keinen Energieverbrauch, gilt der Verbrauch dauerhaft. |
| **Status** | Daran erkennt die Integration, wann ein Lauf beginnt und endet. |
| **Programm** | Verbrauch und Dauer werden je Programm gelernt (Median der letzten fünf Läufe). |
| **Energieverbrauch** | Zähler des Geräts oder seiner Mess-Steckdose (kWh oder Wh). |
| **Restzeit oder Ende** | Damit ist die Dauer schon vor dem ersten Lauf bekannt. |
| **Danach läuft** | Optional: das Gerät, das meistens direkt danach läuft, z. B. der Trockner nach der Waschmaschine. Erscheint, sobald ein zweites Gerät angelegt ist. |

**Waschen und Trocknen zusammen planen:** *Danach läuft* wählst du in der Seitenleiste unter
**Batterieplaner → Geräte** oder über *Gerät ändern*. Damit sucht die Integration die Startzeit, zu der beide
Läufe zusammen am günstigsten sind. Der späteste Start gilt weiter für das erste Gerät. Das zweite startest du
wie gewohnt selbst. Bis dahin rechnet die Batterie seinen Lauf als „voraussichtlich“ mit ein; startet es
nicht binnen zwei Stunden, entfällt er.

**Startvorwahl am Gerät:** Stellst du den Start bei Miele oder Home Connect am Gerät oder in der App ein,
erkennt die Integration das und rechnet den Lauf in den Batterieplan ein. Bei Miele SmartStart ist das der
späteste Start; plant eine Automation einen früheren, gilt dieser.

Jedes Gerät bekommt zwei Sensoren: **Geplanter Start** und **Verbrauch pro Lauf** (mit den gelernten
Werten je Programm).

**Gerät starten lassen:** Ein *Blueprint* ist eine fertige Vorlage für eine Automation. Auf *Blueprint
importieren* klicken, *Automation erstellen* und die Felder ausfüllen. Dieselben Links stehen in der
Seitenleiste unter **Batterieplaner → Geräte**. Schritt für Schritt steht alles in der
[FAQ](FAQ.md#waschmaschine-trockner-oder-geschirrspüler-zur-günstigsten-zeit-starten).

- **Miele:** Am Gerät SmartStart mit dem spätesten Start einstellen. Die Automation sucht in diesem
  Zeitfenster den günstigsten Start und prüft ihn alle 30 Minuten neu.
- **Home Connect:** Per Taster dein Standardprogramm einplanen, oder das Gerät einschalten und das Programm
  stehen lassen – einzeln oder beides zusammen.
- **Alle anderen:** Du trägst die Aktion ein, mit der dein Gerät startet, z. B. einen Schalter.

| Gerät | Blueprint |
|---|---|
| **Miele** (SmartStart bzw. Startvorwahl) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fmiele.yaml) |
| **Bosch, Siemens, Neff, Gaggenau** (Home Connect) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fhome_connect.yaml) |
| **Alle anderen** – du legst selbst fest, wie dein Gerät startet | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fany_appliance.yaml) |

> **Tipp:** Blueprints werden getrennt von der Integration aktualisiert. Die neueste Fassung holst du dir, indem
> du den Blueprint in der Blueprint-Übersicht von Home Assistant erneut importierst. Deine Automationen und
> Eingaben bleiben erhalten.

**Für eigene Automationen: Aktion `smart_battery_planner.best_start`** – liefert die beste Startzeit als Antwort:

| Parameter | Bedeutung |
|---|---|
| `appliance` | Das angelegte Gerät. Ohne Gerät `duration` und `energy` angeben. |
| `latest_start` / `latest_end` | Spätester Start bzw. spätestens fertig. Ohne Grenze gelten die nächsten 24 Stunden. |
| `reserve` | `true`: Der Lauf wird in den Batterieplan eingerechnet. Startet das Gerät nicht binnen 30 Minuten nach der geplanten Zeit, verfällt er. |
| `program`, `duration`, `energy` | Lauf genauer angeben (min, kWh). Standard: gewähltes Programm, gelernte Werte. |
| `config_entry_id` | Nur ohne Gerät und bei mehreren Instanzen nötig. |

Die Antwort enthält `start`, `end`, `delay_seconds` (Sekunden bis zum Start), `cost` und `cost_now`
(Kosten des Laufs zur besten Zeit bzw. sofort), `savings`, `energy_kwh`, `duration_minutes`,
`energy_source` (`learned`, `learned_other`, `configured` oder `given`), `deadline_met` und
`prices_until`. Ist beim Gerät *Danach läuft* eingestellt, gelten die Kosten für beide Läufe, und `follow_up`
nennt `name`, `start`, `end` und `energy_kwh` des zweiten. Gesucht wird nur, soweit Strompreise bekannt sind; die für morgen kommen meist gegen
13 Uhr.

> Weitere Hersteller ergänzen: Eine Zeile in
> [`appliance_profiles.py`](custom_components/smart_battery_planner/appliance_profiles.py) genügt, damit
> die Sensoren ihrer Geräte erkannt werden. Wie du einen eigenen Blueprint beiträgst, steht
> [hier](blueprints/README.md).

## Großverbraucher

Optional: Wärmepumpe, Wallbox und andere große Verbraucher sagt die Integration getrennt vom übrigen Haushalt
vorher. So reicht die Batterie auch an kalten Tagen für die teuren Stunden, und ein ladendes Auto bringt den
gelernten Hausverbrauch nicht durcheinander. Gesteuert werden diese Verbraucher nicht.

**Anlegen:** *Einstellungen → Geräte & Dienste → Smart Battery Planner → Großverbraucher hinzufügen*, die *Art*
und möglichst das *Gerät* auswählen. Passende Sensoren werden vorausgefüllt.

| Art | So wird vorhergesagt | Felder |
|---|---|---|
| **Wärmepumpe** | Verbrauch je Tag nach der Außentemperatur, verteilt auf die üblichen Stunden | *Leistung*, *Wetterdienst*, optional *Außentemperatur* (eigener Außenfühler) |
| **Wallbox** | nur, solange das Auto lädt oder das Laden geplant ist | *Leistung*, *Batterie nicht ins Auto entladen*, optional *Geplanter Ladebeginn*, *Geplantes Ladeende*, *Restenergie* |
| **Anderer Verbraucher** | zu den üblichen Tageszeiten | *Leistung* |

Der Netzzähler muss den Verbraucher mit erfassen. Nach etwa einer Woche mit Messwerten wird er getrennt
vorhergesagt, vorher gehört er zum gelernten Hausverbrauch. Die Wärmepumpe braucht außerdem mindestens 7 Tage mit
unterschiedlichen Temperaturen. Mit einem eigenen Außenfühler nutzt die Integration dafür auch die gespeicherten
Werte der vergangenen Monate.

**Batterie und Auto:** Mit *Batterie nicht ins Auto entladen* (Standard: an) versorgt die Batterie nur das übrige
Haus, solange das Auto lädt. Lässt sich ihre Entladeleistung nicht einstellen, hält sie in dieser Zeit.

> **Tipp:** Für das Laden des Autos empfehlen wir [evcc](https://evcc.io). evcc steuert das Auto, der
> Batterieplaner die Hausbatterie. Die Einrichtung steht in der
> [FAQ](FAQ.md#wie-spielen-evcc-und-der-batterieplaner-zusammen).

## Mehrere Batterien / Systeme

Für jedes System eine eigene Instanz anlegen (*Integration hinzufügen → Smart Battery Planner*). Jede
Instanz hat eigene Entitäten, einen eigenen Plan und eine eigene Ersparnis.

Teilen sich mehrere Systeme **einen Stromzähler**:

- **Anteil am Hausverbrauch** (Bereich *Messung & Prognose*) aufteilen, z. B. je 50 %. Jede Batterie
  plant dann ihren Teil des Verbrauchs ein, und die Nulleinspeisung wird ebenfalls aufgeteilt.
- Bei **Wechselrichter-Ausgangsleistung** in jeder Instanz **alle** Wechselrichter auswählen, damit der
  Hausverbrauch richtig gelernt wird.
- Als **PV-Prognose** je Instanz die Einträge der Module wählen, die dieses System laden – oder die
  Gesamtprognose über den *Faktor PV-Prognose* aufteilen.
- Jede Steuer-Entität gehört zu genau einer Instanz; der Assistent schlägt nur Batterien vor, die noch
  keiner Instanz zugeordnet sind.

Eine Gesamt-Ersparnis bildest du mit dem Helfer *Sensoren kombinieren* (Summe) aus den
*Ersparnis gesamt*-Sensoren.

## EcoFlow und andere Cloud-Batterien

Powerstations wie die EcoFlow Delta oder River mit Mikro-Wechselrichter (z. B. PowerStream) hängen an
einer Cloud, melden sich mal verspätet und schalten sich bei leerem Akku ganz ab. Die Integration
bringt dafür einiges mit – nützlich für alle Batterien, die über eine Cloud angebunden sind:

- **Ladestand trotz Verbindungsabbruch:** Ein zweiter Ladestand-Sensor (z. B. der des
  Mikro-Wechselrichters) springt ein; fehlt jeder Wert, rechnet die Integration den Ladestand aus den
  Messungen der smarten Steckdosen weiter. Alte, stehen gebliebene Werte erkennt sie.
- **Planung ohne jeden Ladestand:** Nach einem Neustart mit leerer, abgeschalteter Batterie plant die
  Integration, als wäre sie leer – und lädt, sobald es sich lohnt.
- **Leere Batterie wieder aufwecken:** Mit *Batterie → Erweitert → Batterie bei Verbindungsverlust
  aufwecken* schaltet die Integration kurz das Netzladen ein, wenn kein Ladestand mehr kommt – eine
  eigene Automation dafür brauchst du nicht.
- **Nulleinspeisung über den Mikro-Wechselrichter:** Die Abgabe ins Haus folgt dem Stromzähler. Beim
  *Halten* geht der Sonnenstrom weiter ins Haus, die gespeicherte Energie bleibt für später – auch wenn
  der Regler nur grobe Schritte anbietet.
- **Betriebsmodus umschalten:** Eine Modus-Auswahl wie „Vorrang Speichern“ / „Vorrang Versorgen“ stellt
  die Integration je nach Plan um.
- **Netzladen über eine smarte Steckdose** vor dem AC-Eingang – schnell und unabhängig von der Cloud;
  ihre Messung zeigt genau, wie viel aus dem Netz geladen wurde.
- **Rücksicht auf die Cloud:** Geschaltet wird nur bei Änderungen und mit einstellbarem Mindestabstand.

Welche Entitäten bei EcoFlow wohin gehören, steht in der FAQ unter
**[EcoFlow PowerStream mit Delta/River](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md#ecoflow-powerstream-mit-deltariver-integration-ecoflow_cloud)**.

> **Tipp:** Trage denselben minimalen Ladestand in der Integration und in der App des Herstellers ein,
> dann rechnet die Planung mit der Energie, die wirklich nutzbar ist. Bei Batterien, die nach einem
> Verbindungsverlust erst nach einem Neustart zurückkommen (z. B. EcoFlow Delta), besser 0 % lassen und
> *Batterie bei Verbindungsverlust aufwecken* einschalten – siehe
> [FAQ](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md#meine-batterie-verliert-regelmäßig-die-verbindung).

## Wie gerechnet wird

<details>
<summary>Details zur Planung, Ersparnis und Sicherheit</summary>

- **Planung:** Dynamische Programmierung über alle Preisabschnitte (15 oder 60 min) und den Ladestand in
  1-%-Schritten. Je Abschnitt wird *Laden aus Netz*, *Halten* oder *Entladen* gewählt, sodass die
  Stromkosten über den ganzen Zeitraum am niedrigsten sind. Geladen wird nur, wenn
  `Preis jetzt ÷ Wirkungsgrad + Mindest-Preisvorteil < Preis, zu dem die Energie später gebraucht wird`.
  Energie, die am Ende des bekannten Zeitraums noch in der Batterie ist, behält ihren Wert: Für den
  Tag danach schätzt die Integration die Preise aus denselben Uhrzeiten des Vortags und rechnet aus,
  was die Restenergie dort spart – die erste kWh ersetzt die teuerste Stunde, weitere günstigere
  Stunden, mehr als das Haus braucht ist höchstens so viel wert wie günstiges Nachladen (Idee aus
  [Akkudoktor-EOS](https://github.com/Akkudoktor-EOS/EOS)). Weil das nur eine Schätzung ist, zählt sie
  zur Hälfte (die andere Hälfte zum niedrigsten bekannten Preis) und 2 ct niedriger – gekauft wird
  dafür nicht, die Batterie wird nur nicht unnötig vor einem teuren Morgen geleert.
- **Günstige Phasen** (Schwelle, negative Preise): Am Ende der Phase soll die Batterie voll sein; der
  Planer wählt dafür die günstigsten Abschnitte.
- **Lade- und Entladeleistung** sind harte Grenzen: Pro Abschnitt passt nur `Leistung × Dauer` in die
  Batterie (15 min bei 800 W = 0,2 kWh). Reicht das günstigste Zeitfenster nicht, nutzt der Plan die
  nächstgünstigen Abschnitte – so viele, wie sich nach Verlusten lohnen.
- **Halten:** Mit PV-Erzeugungssensor reicht die Integration PV-Strom bis zum aktuellen Bedarf ins Haus
  durch; der Überschuss lädt die Batterie.
- **Ersparnis:** Geladene Energie kommt mit ihren Kosten in einen „Topf“ (Netz: Preis beim Laden, PV:
  Einspeisevergütung). Beim Entladen gilt: `entladene kWh × aktueller Preis − Kosten der verbrauchten
  Energie` (inklusive Verluste). Der Topf wird laufend mit dem Ladestand abgeglichen, damit verpasste
  Zählerstände die Kosten der gespeicherten Energie nicht verfälschen. Aktualisiert die Batterie ihre
  Zähler nur selten (manche Cloud-Geräte einmal am Tag), zählt Netzladen sofort über den Zähler für
  Netzladen und Entladen über den sinkenden Ladestand; springt der Batteriezähler später, wird damit
  verrechnet.
- **PV-Prognose-Abgleich:** Die Prognose jeder Stunde wird mit der gemessenen PV-Erzeugung verglichen.
  Nach 7 Tagen mit Messwerten wird je Tagesstunde der Median von *gemessen ÷ Prognose* der letzten
  4 Wochen angewendet (begrenzt auf 0,5–1,5). Nicht gezählt werden Stunden mit voller Batterie (die
  Module werden dann abgeregelt), Stunden ohne Messwert und Tage, an denen fast nichts gemessen wurde.
  Liegt die Abweichung dauerhaft unter 70 % oder über 130 %, erscheint eine Reparaturmeldung.
- **Verbrauch lernen:** Hausverbrauch = Netzbezug − Einspeisung + Wechselrichter-Ausgang −
  AC-Ladeleistung, aus den stündlichen Mittelwerten des Verlaufs. Stunden, in denen einer dieser Werte
  fehlt, werden ausgelassen. [Großverbraucher](#großverbraucher) und Haushaltsgeräte mit Energiezähler werden
  herausgerechnet und getrennt vorhergesagt.
- **Kleinstmengen:** Laden oder Entladen beginnt erst ab 2 % der Kapazität. So schaltet eine volle Batterie nicht
  wegen ihres Standby-Verlusts und eine leere nicht wegen des letzten Prozents hin und her.
- **Wirkungsgrad:** Erreicht die Batterie einen Ladestand erneut, ergibt `entladen ÷ geladen` im
  Zeitraum dazwischen den echten Gesamtwirkungsgrad. Mit *AC-Ladeleistung der Batterie* und
  *Wechselrichter-Ausgangsleistung* zählt die Integration selbst an den Steckdosen mit (Ausgang minus
  PV-Erzeugung; Durchläufe mit nennenswerter Sonne werden übersprungen), sonst nimmt sie die
  Energiezähler der Batterie. Geplant wird damit ab drei Messungen, mit dem Median der letzten fünf –
  ein einzelner ungewöhnlicher Durchlauf verschiebt den Plan so nicht allein.
- **Neuplanung:** alle 5 Minuten, zu jedem Viertelstundenwechsel und sofort, wenn der Ladestand nach
  einem Aussetzer wieder vorliegt.
- **Ladestand bei Verbindungsabbrüchen:** Liefern Haupt- und zweiter Sensor einen Wert, gilt der zuletzt
  gemeldete. Fehlt jeder aktuelle Wert, rechnet die Integration den Ladestand bis zu 12 Stunden aus den
  gemessenen Leistungen weiter und gleicht ihn mit dem nächsten echten Wert ab. Der Sensor
  *Ladestand (Planung)* zeigt den jeweils verwendeten Wert; die Karte zeichnet daraus den Verlauf.
- **Ohne jeden Ladestand** (z. B. nach einem Neustart, während eine leere Batterie offline ist) plant
  die Integration, als wäre die Batterie leer. So wird weiter geladen, wenn es sich lohnt – das weckt
  viele Geräte wieder auf, und der nächste echte Wert ersetzt die Annahme. Optional
  (*Batterie → Erweitert → Batterie bei Verbindungsverlust aufwecken*) schaltet sie dann nach
  10 Minuten kurz das Netzladen ein, damit eine Batterie, die sich bei leerem Akku abschaltet, ihren
  Stand meldet – höchstens 3-mal im Abstand von 30 Minuten.
- **Sicherheit:** Aus dem Netz geladen wird nur mit vorliegenden Preisen. Beim
  Deaktivieren der Integration wird das Netzladen ausgeschaltet. Geschaltet wird nur bei Änderungen und
  mit Mindestabstand. Fehlen Preise länger als 3 Stunden, erscheint eine Reparaturmeldung.
- **Ressourcen:** Die Integration nutzt nur Bibliotheken, die Home Assistant mitbringt. Die Planung läuft
  im Hintergrund, die Verbrauchsstatistik wird einmal täglich gelesen, Zustände werden verzögert
  gespeichert, und die großen Plan-Attribute bleiben außerhalb der Datenbank.

> **Tipp:** Viele Akkus laden kurz vor voll langsamer (oft ab etwa 90 %). Trage dann eine realistische
> Ladeleistung oder einen etwas niedrigeren maximalen Ladestand ein, damit der Plan zur Ladekurve passt.

</details>

## Entfernen

1. *Einstellungen → Geräte & Dienste →* „Smart Battery Planner“ → beim Eintrag Menü ⋮ → **Löschen**.
   Bei mehreren Batterien jeden Eintrag einzeln. Mit dem letzten verschwindet auch die Seite
   **Batterieplaner** aus der Seitenleiste. Gelernter Verbrauch, Ersparnis und Wirkungsgrad werden mit
   gelöscht.
2. Karten der Integration aus deinen Dashboards entfernen und Automationen anpassen, die
   Sensoren der Integration nutzen.
3. In HACS (ab Home Assistant 2026.11: *Einstellungen → Marketplace*) „Smart Battery Planner“ → Menü ⋮ →
   **Entfernen**, dann Home Assistant neu starten.

Beim Löschen schaltet die Integration das Laden aus dem Netz ab. Die Ausgangsleistung des
Wechselrichters bleibt auf dem zuletzt eingestellten Wert – stell sie bei Bedarf in der App des
Herstellers oder in Home Assistant wieder ein.

## Begriffe

| Begriff | Bedeutung |
|---|---|
| **Ladestand (SoC)** | Wie voll die Batterie ist, in Prozent. |
| **Nutzbare Kapazität** | Energie, die du der Batterie tatsächlich entnehmen kannst, in kWh. |
| **Netzladen** | Laden der Batterie mit Strom aus dem Netz (statt aus PV). |
| **Wirkungsgrad** | Anteil der geladenen Energie, der beim Entladen wieder herauskommt (z. B. 85 %). Der Rest geht beim Laden, Speichern und Umwandeln verloren. |
| **Nulleinspeisung** | Die Batterie gibt genau so viel ab, wie das Haus gerade braucht – gemessen am Stromzähler. |
| **Dynamischer Tarif** | Stromtarif, dessen Preis sich stündlich oder viertelstündlich ändert (z. B. Tibber). |
| **Instanz** | Eine eingerichtete Kopie der Integration – eine pro Batteriesystem. |
| **Lade-Schwellenpreis** | Bis zu diesem Preis lohnt es sich gerade, eine weitere kWh zu laden. |

---

## English summary

<p align="center"><img src="assets/overview-en.svg" alt="Overview: electricity prices, PV forecast, grid meter, battery, inverter and household appliances feed the planner; it learns consumption, computes the plan, applies rules, finds the cheapest start for appliances and secures the state of charge; the results are automatic control, cheaply started appliances, savings, efficiency, a sidebar page with cards and sensors" width="900"></p>

<p align="center"><img src="assets/setup-en.svg" alt="Typical installation: which device fills which field of the integration" width="900"></p>

**Your home battery charges when electricity is cheap and powers the house when it is expensive.**
Smart Battery Planner is a Home Assistant integration that looks at the electricity prices of the
coming hours (e.g. Tibber, Nord Pool or any sensor with a price forecast), the PV forecast and your
usual consumption, and works out when charging, holding and discharging pays off most. It can control
the battery itself, and it shows how much money the battery saves and how efficient it really is.

It is **brand neutral**: it uses entities that already exist in Home Assistant and controls any battery
through generic `switch`/`number`/`select` entities. Brands in this README are examples only.

**What you need:** a state-of-charge sensor (%), a price source with forecast, the battery's usable
capacity and max. charge/discharge power. Recommended: grid power at the main meter (consumption
learning), a PV forecast and the battery's charged/discharged energy counters (savings and efficiency).
Control entities are optional; without them the integration gives recommendations.

**Getting started:** in HACS search for "Smart Battery Planner", download it, restart and add the
integration.
The setup assistant first asks how the installation is built (power station with micro
inverter, hybrid inverter, AC battery), which integrations provide battery, inverter and meter, and
which smart plugs measure the battery and the inverter – then it pre-fills every field. Start in mode *Recommend only*, watch the plan on the
bundled dashboard card for a day, then switch to *Automatic*.

**Features:** cost-optimal schedule including losses, always-charge threshold, negative-price
filling, "fill up when cheap" (when charging / cheapest hours of the day / well below average), a
consumption margin, optional grid-friendly PV charging, automatic round-trip efficiency measurement, savings
tracking (cheap grid charging vs. PV), several batteries on one meter, robust state of charge for cloud
devices such as EcoFlow Delta/River with PowerStream (fallback sensor, stale-value detection,
energy-balance estimate exposed as a planning state-of-charge sensor, planning without any state of
charge, optional wake-up pulse for batteries that switch off when empty, zero export through the
micro inverter), a sidebar page "Battery planner" with overview, a filterable and sortable
history and plan table (what the battery did and what it will do next, with a reason for each planned block), all settings grouped by topic and a
diagnosis tab that explains why the plan does (not) charge from the grid and checks sensors, their
history, learned consumption, efficiency and stored energy, with a diagnostics file to download; several PV forecasts summed up and
corrected per hour of the day from the measured production; a one-off mode "charge full once when
cheapest" that returns to automatic afterwards; and a dashboard card with
configurable elements and colors, an optional state-of-charge axis and the planned cost of the
stored energy, plus a "cheap times" card (`custom:smart-battery-planner-price-card`) that shows the
price now, whether waiting pays off and the cheapest windows for a chosen run time – solar surplus the
battery cannot take counts at the feed-in price – and an "energy flow" card
(`custom:smart-battery-planner-flow-card`) that shows what the planner is doing right now and where
the house gets its power from (grid, PV, battery). Household appliances can be added to an instance:
the action `smart_battery_planner.best_start` returns the cheapest start time of a washing machine,
dryer or dishwasher – prices, solar power and battery calculated together – and the battery plan counts
the run; energy and duration are learned per program, and a delayed start set on a Miele or Home Connect
appliance is recognized. Blueprints start Miele, Home Connect and any other
appliances at that time: Miele within the SmartStart window set on the appliance, Home Connect by a button or
after switching the appliance on ([import](blueprints/README.md)). Large consumers can be added as well: a heat
pump is forecast from the outdoor temperature, a wallbox only while the car charges or charging is planned, and
the battery does not discharge into the car. For charging the car we recommend [evcc](https://evcc.io): evcc
controls the car, the planner the home battery. See the
[FAQ](https://github.com/xaxix/smart-battery-planner/blob/main/FAQ.md) (German) and the
[CHANGELOG](CHANGELOG.md). **Removing:** delete each entry under *Settings → Devices & services*
(the sidebar page and the stored data go with the last one), remove the cards from your dashboards,
then remove it in HACS and restart. Questions and experiences are welcome in the
[Home Assistant Community thread](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372).

## Development

### Qualitätsstufe

Home Assistant bewertet Integrationen mit der
[Integration Quality Scale](https://contributors.home-assistant.io/core/quality-scale/) (Bronze, Silber,
Gold, Platin). Eingestuft werden dort nur Integrationen, die zu Home Assistant selbst gehören – für
Integrationen aus HACS gibt es keine offizielle Einstufung. Das Abzeichen oben ist deshalb **kein
offizielles Siegel**, sondern sagt: Die Integration erfüllt die Regeln bis Platin. Den Stand jeder
Regel – erfüllt oder mit Begründung nicht zutreffend – kannst du in
[`quality_scale.yaml`](custom_components/smart_battery_planner/quality_scale.yaml) nachlesen. Was sich
prüfen lässt, prüft die CI bei jeder Änderung: Tests mit über 95 % Abdeckung in jedem Teil des Codes,
strenge Typprüfung (mypy), hassfest und HACS. Neue oder geänderte Regeln nehmen wir laufend auf.

*Not an official rating – Home Assistant only grades core integrations. The integration meets the rules
up to Platinum; each rule is tracked in `quality_scale.yaml`, and tests, strict typing, hassfest and
HACS run in CI on every change.*

### Tests

```bash
pip install -r requirements_test.txt
pytest
```

License: [MIT](LICENSE)
