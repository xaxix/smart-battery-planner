# Seitenleiste „Batterieplaner“

[English](../en/sidebar.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Nach der Einrichtung erscheint in der Seitenleiste von Home Assistant der Eintrag **Batterieplaner** (für
Administratoren). Hast du mehrere Instanzen, wählst du sie oben rechts aus.

**Inhalt:** [Übersicht](#übersicht) · [Verlauf & Plan](#verlauf--plan) · [Bilanz](#bilanz) · [Geräte](#geräte) ·
[Einstellungen](#einstellungen) · [Diagnose](#diagnose)

## Übersicht

Kacheln zeigen auf einen Blick:

- **Aktion** und **Modus** – der Modus lässt sich hier direkt umschalten.
- **Ladestand** mit seiner Quelle.
- **Preis jetzt** und **Kosten gespeicherte Energie** (pro entnommener kWh, mit Verlusten).
- **Ersparnis heute** und **gesamt**.
- **Gemessener Wirkungsgrad** und Treffsicherheit der **PV-Prognose** – mit Fortschritt, solange noch gemessen
  wird.

Darunter steht die [Karte Batterieplan](cards.md#karte-batterieplan). Schraffiert siehst du, wann heute geladen,
entladen oder eingespeist wurde.

<p align="center"><img src="../../assets/panel-preview.png" alt="Übersicht in der Seitenleiste: Kacheln mit Aktion, Modus, Ladestand, Preis, Kosten der gespeicherten Energie, Ersparnis, Wirkungsgrad und PV-Prognose, darunter das Diagramm" width="720"></p>

## Verlauf & Plan

Eine Tabelle zeigt, was die Batterie wann gemacht hat und was sie als Nächstes vorhat. Jede Zeile ist ein
Abschnitt mit gleicher Aktion: Beginn, Ende, Ladestand, geladene und entladene Energie, Ø Strompreis und
Ersparnis.

- **Vergangenes** stammt aus dem Verlauf von Home Assistant (Standard: 10 Tage).
- **Geplantes** steht unter der Linie *Jetzt*, mit dem **Grund** – z. B. „Günstig laden für die teuren Stunden ab
  18:00“.
- **Haushaltsgeräte** haben eigene Zeilen mit Startzeit, Programm und Verbrauch, ebenso laufendes und geplantes
  Laden des Autos. Startet ein Gerät erst nach Mitternacht, wähle *Nächste 2 Tage*.
- **Filtern** kannst du nach Zeitraum, *Vergangenheit* / *Planung* und Aktion, **sortieren** per Klick auf jede
  Spalte.
- **Ladeleistung:** Die Spalte zeigt die mittlere Leistung beim Netzladen. So fällt sofort auf, wenn die Batterie
  langsamer lädt als eingestellt. Mit *Ladeleistung zeigen* blendest du sie aus.

<p align="center"><img src="../../assets/panel-history.png" alt="Verlauf und Plan: Tabelle mit vergangenen Zeilen, darunter nach der Linie Jetzt die geplanten Zeilen mit Begründung; darüber Filter für Zeitraum, Vergangenheit, Planung und Aktionen" width="720"></p>

> **Tipp:** Mit *Nur mit Energiefluss* und einem Klick auf *Aus PV geladen* siehst du sofort, wann die Sonne am
> meisten in die Batterie gebracht hat. Für längere Zeiträume als 10 Tage in den Einstellungen von Home Assistant
> die Aufbewahrung des Verlaufs (`recorder: purge_keep_days`) erhöhen.

## Bilanz

Die Bilanz zeigt, wie viel die Planung wirklich bringt. Oben stehen deine Stromkosten in vier Varianten:

- **Ohne Batterie:** Das Haus nimmt allen Strom direkt aus Netz und PV.
- **Batterie ohne Planung:** Sie speichert nur überschüssigen Sonnenstrom und versorgt das Haus, sobald sie kann.
  So arbeiten die meisten Batterien ab Werk.
- **Feste Regel:** eine typische Preis-Automation. Sie lädt in den günstigsten 10 % jedes Tages aus dem Netz und
  entlädt in den günstigsten 30 % nicht. Den Sonnenstrom der nächsten 24 Stunden kennt sie dabei genau.
- **Mit Planung:** was tatsächlich passiert ist, gemessen am Stromzähler.

Der Unterschied zur Batterie ohne Planung ist der **Vorteil der Planung**. Im Winter kommt er fast nur vom
günstigen Laden aus dem Netz, im Sommer auch davon, Sonnenstrom für die teuren Abendstunden aufzuheben.

<p align="center"><img src="../../assets/panel-balance.png" alt="Bilanz: Stromkosten ohne Batterie, mit Batterie ohne Planung, mit fester Regel und mit Planung als Balken, darunter die Tabelle je Monat" width="720"></p>

### Was wird verglichen?

- **Nachgerechnet:** Die ersten drei Varianten entstehen aus deinem gemessenen Verbrauch, der PV-Erzeugung und
  denselben Preisen. Dafür braucht die Integration die *AC-Ladeleistung der Batterie* und die
  *Wechselrichter-Ausgangsleistung*.
- **Verschleiß:** Jede kWh, die eine Batterie abgibt, kostet in allen Varianten den *Mindest-Preisvorteil*. Eine
  Variante, die viel mehr umsetzt, steht so nicht besser da, als sie ist.
- **Ausgelassene Stunden:** Stand ein Messwert eine Stunde oder länger still oder war die Batterie nicht
  erreichbar, bleibt diese Zeit außen vor. Unter dem Ergebnis steht, wie viele Stunden verglichen wurden.

### Die Tabelle je Monat

Sie zeigt, wie viel aus dem Netz und aus PV geladen, entladen und ins Netz eingespeist wurde und wie viel die
Batterie gespart hat. Die Werte reichen bis zur Einrichtung der Integration zurück. Die Ersparnis ist dieselbe wie
auf den Kacheln. Vom Vergleich oben kann sie abweichen, vor allem, wenn dort viele Stunden fehlen.

Abgeschlossene Monate rechnet die Integration nur einmal. Änderst du eine Einstellung, die die Bilanz beeinflusst,
rechnet sie alles neu. Wurden alte Werte in der Langzeitstatistik korrigiert, setzt der Knopf **„Bilanz neu
berechnen“** die gespeicherten Monate zurück.

## Geräte

Deine [Haushaltsgeräte](appliances.md#haushaltsgeräte) mit Status, laufendem oder geplantem Start, erwartetem
Verbrauch und Dauer des nächsten Laufs und den gelernten Werten je Programm. Von hier geht es zu *Gerät
hinzufügen* und zu den Blueprints, die deine Geräte starten. Darunter stehen die
[Großverbraucher](appliances.md#großverbraucher) mit Leistung und erwartetem Verbrauch der nächsten 24 Stunden.

<p align="center"><img src="../../assets/panel-appliances.png" alt="Geräte: Geschirrspüler mit geplantem Start und gelerntem Verbrauch je Programm, laufende Waschmaschine und Trockner, darunter Links zu den Blueprints sowie Wärmepumpe und Wallbox mit erwartetem Verbrauch" width="720"></p>

## Einstellungen

Alle Felder der Konfiguration, nach Themen geordnet – *Batterie*, *Laden aus dem Netz*, *Entladen &
Wechselrichter*, *Betriebsmodus von Batterie oder Wechselrichter*, *Stromzähler & Verbrauch*, *PV & Prognose*,
*Strompreis* und *Strategie* (jede Regel als eigener einklappbarer Block) – mit denselben Erklärungen und
Prüfungen wie unter *Konfigurieren*. Jeder Bereich wird einzeln gespeichert; die Integration lädt danach mit den
neuen Einstellungen.

**Anlage geändert?** Hast du ein Gerät getauscht, eine Mess-Steckdose ergänzt oder eine Integration neu
eingerichtet, lässt du die Felder vom Assistenten neu vorbelegen: *Assistent öffnen → Konfigurieren → Anlage &
Assistent*. Er schlägt nur Entitäten der Geräte vor, die du angibst.

## Diagnose

Die Diagnose beantwortet **„Warum lädt sie heute Nacht nicht?“** mit den Zahlen des aktuellen Plans: günstigster
Preis, was eine kWh aus der Batterie dann kostet und wie viel in den teuren Stunden gebraucht wird. Außerdem prüft
sie die Einrichtung, jeweils mit einem Hinweis, was du ändern kannst:

- Liefern alle Sensoren Werte, und reicht ihr Verlauf für das Lernen?
- Wirkt der gelernte Verbrauch plausibel?
- Passen die Leistungssensoren eines Hybrid-Wechselrichters zusammen?
- Wie stehen Wirkungsgrad, gespeicherte Energie, Ersparnis und PV-Prognose?

Dort lassen sich auch Ersparnis, Wirkungsgrad-Messung und PV-Prognose-Abgleich neu beginnen.

<p align="center"><img src="../../assets/panel-diagnose.png" alt="Diagnose: Erklärung zum Laden aus dem Netz sowie Prüfungen zu Ladestand, Preisen, Sensoren, gelerntem Verbrauch, Wirkungsgrad, gespeicherter Energie, Verlauf und PV-Prognose" width="720"></p>

### Diagnose-Datei

*Batterieplaner → Diagnose →* ganz unten **Diagnose-Datei herunterladen**. Alternativ: *Einstellungen → Geräte &
Dienste → Smart Battery Planner →* drei Punkte beim Eintrag *→ Diagnose herunterladen*.

Sie enthält deine Einstellungen, den aktuellen Plan, die gelernten Werte, die Bilanz und die gemessene Energie je
Leistungssensor der letzten 10 Tage. Tibber-Zuhause sowie Anwesenheits- und Rückkehr-Helfer sind geschwärzt. Die
Namen deiner Sensoren und dein typischer Verbrauch je Stunde stehen darin.

> **Tipp:** Schick die Datei im Forum als private Nachricht.
