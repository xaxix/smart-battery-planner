# Einrichtung

[English](../en/setup.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Der Assistent startet beim Hinzufügen der Integration und führt durch fünf Schritte. Installation und Kurzfassung
stehen auf der [Startseite](../../README.de.md#installation-und-einrichtung).

**Inhalt:** [Die Schritte](#die-schritte) · [Was gehört wohin?](#was-gehört-wohin) · [Hinweise zu einzelnen
Feldern](#hinweise-zu-einzelnen-feldern) · [Später ändern](#später-ändern) · [Alle Felder](#alle-felder) ·
[Anwesenheit und Urlaub](#anwesenheit-und-urlaub) · [Entfernen](#entfernen) · [Begriffe](#begriffe)

## Die Schritte

### Deine Anlage

Der Assistent fragt zuerst, wie deine Anlage aufgebaut ist:

| Frage | Wofür |
|---|---|
| **Wie ist die Batterie angeschlossen?** – Powerstation mit Mikro-Wechselrichter, Hybrid-Wechselrichter, Batterie mit eigenem Wechselrichter, nur Empfehlungen | passende Voreinstellungen, z. B. Nulleinspeisung und zweiter Ladestand-Sensor bei einer Powerstation; bei „nur Empfehlungen“ bleibt die Steuerung leer |
| **Integration der Batterie / des Wechselrichters / des Stromzählers** – zur Auswahl stehen die Integrationen deines Home Assistant | Vorschläge kommen nur von diesen Geräten |
| **Mess-Steckdose vor der Batterie** | daraus Schalter Netzladen, AC-Ladeleistung und aus dem Netz geladene Energie |
| **Mess-Steckdose am Wechselrichter** | daraus die Wechselrichter-Ausgangsleistung |

Alle Fragen sind optional. Danach sucht die Integration passende Entitäten – anhand von Gerätetyp, Einheit und
Namen – und füllt alle Felder vor. Du prüfst die Vorschläge und ergänzt, was fehlt. Jedes Feld zeigt die erwartete
Einheit und ein Beispiel. Selten benötigte Einstellungen liegen im eingeklappten Abschnitt **„Erweitert“** und
starten mit sinnvollen Werten.

### Batterie

Ladestand-Sensor, nutzbare Kapazität, maximale Lade- und Entladeleistung. Die *nutzbare* Kapazität ist die
Energie, die du wirklich entnehmen kannst (steht im Datenblatt). Unter „Erweitert“: minimaler und maximaler
Ladestand, Wirkungsgrad, zweiter Ladestand-Sensor für Geräte mit Verbindungsabbrüchen.

### Strompreis

Tibber, Nord Pool oder ein beliebiger Preis-Sensor mit Vorschau in den Attributen. Bei reinen Börsenpreisen (Nord
Pool, EPEX Spot) unter „Erweitert“ Netzentgelte/Zusatzkosten und Mehrwertsteuer eintragen, damit die Preise deinem
Tarif entsprechen. Tibber liefert bereits Endkundenpreise.

### Batterie-Steuerung

Leer lassen, wenn die Integration nur planen und empfehlen soll. Für automatische Steuerung die Entitäten deiner
Batterie eintragen:

- *Schalter Netzladen* oder *Ladeleistung Netzladen* – damit die Batterie aus dem Netz lädt.
- *Entladeleistung* – wie viel die Batterie ins Haus abgibt.
- *Modus-Auswahl* – ein Betriebsmodus der Batterie (z. B. „Eigenverbrauch“, „Zwangsladen“). Danach ordnest du
  jeder Aktion die passende Option zu.

Welche Entitäten bei verbreiteten Geräten passen, steht unter [Empfohlene Einstellungen](devices.md).

### Messung & Prognose

Netzleistung (positiv = Bezug, negativ = Einspeisung), Wechselrichter-Ausgang, PV-Erzeugung, Energiezähler der
Batterie und PV-Prognose.

Damit ist die Einrichtung fertig. Die Regeln unter [Strategie](strategy.md) starten mit Standardwerten und lassen
sich später einstellen.

## Was gehört wohin?

Das Schaubild zeigt eine verbreitete Installation: Batterie und Wechselrichter hängen an Mess-Steckdosen, am
Hauptzähler misst ein Leistungsmesser. Jede Nummer steht für ein Gerät; rechts steht, welche Werte es liefert und
in welches Feld sie gehören. Hast du nicht alle Geräte, trägst du einfach ein, was vorhanden ist.

<p align="center"><img src="../../assets/setup.svg" alt="Typische Installation: 1 Hauptzähler liefert die Netzleistung; 2 Mess-Steckdose vor der Batterie liefert Schalter Netzladen, AC-Ladeleistung und aus dem Netz geladene Energie; 3 Mess-Steckdose am Wechselrichter liefert die Wechselrichter-Ausgangsleistung; 4 Batterie liefert Ladestand, Energiezähler und Ladeleistung; 5 Wechselrichter liefert PV-Erzeugung, Entladeleistung, Modus-Auswahl und zweiten Ladestand; 6 Stromtarif liefert die Preisquelle; 7 PV-Prognose" width="900"></p>

## Hinweise zu einzelnen Feldern

### Die richtige Entität finden

Eine *Entität* ist in Home Assistant ein einzelner Messwert oder Schalter, z. B. `sensor.batterie_ladestand`.

Der Assistent schlägt passende Entitäten vor – am treffsichersten, wenn du im ersten Schritt **Deine Anlage** die
Integrationen und Mess-Steckdosen angibst. Zum Prüfen: *Einstellungen → Geräte & Dienste → Entitäten* öffnen und
nach dem Gerät suchen. Die Einheit hilft bei der Zuordnung:

| Feld | Einheit | Woran du sie erkennst |
|---|---|---|
| Ladestand | % | Wert zwischen 0 und 100, steigt beim Laden |
| Netzleistung, Wechselrichter-Ausgang, PV-Erzeugung | W oder kW | ändert sich laufend |
| Energiezähler geladen / entladen | kWh oder Wh | steigt nur an, wird nie kleiner |
| Ladeleistung, Entladeleistung (Steuerung) | W | eine einstellbare Zahl (`number`) |
| Schalter Netzladen | – | `switch` mit an/aus |
| Modus-Auswahl | – | `select` mit mehreren Optionen |

### Kapazität und Leistung

- **Nutzbare Kapazität:** die Energie, die du der Batterie entnehmen kannst, laut Datenblatt (z. B. 2,0 kWh). Bei
  mehreren gekoppelten Akkus die Summe.
- **Max. Ladeleistung aus dem Netz:** mit welcher Leistung die Batterie aus der Steckdose lädt bzw. welche
  Ladeleistung du einstellst (z. B. 800 W).
- **Max. Entladeleistung:** wie viel die Batterie bzw. der Wechselrichter höchstens ins Haus abgibt (z. B. 800 W
  bei einem Balkonkraftwerk).

> **Tipp:** Lädt dein Akku kurz vor voll langsamer, trage einen etwas niedrigeren maximalen Ladestand ein (unter
> „Erweitert“) – dann passt der Plan besser zur echten Ladekurve.

### Netzleistung

Die Netzleistung misst den **ganzen Haushalt am Hauptzähler**: positiv bei Bezug aus dem Netz, negativ bei
Einspeisung. Liefert dein Zähler Bezug und Einspeisung als zwei getrennte Sensoren, trägst du den Bezug bei
*Netzleistung* und die Einspeisung unter „Erweitert“ bei *Einspeiseleistung* ein.

Den Verbrauch lernt die Integration aus der Langzeitstatistik dieses Sensors. Die führt Home Assistant für alle
Leistungssensoren mit Messwert-Statistik – das sind fast alle Zähler-Integrationen.

### Mess-Steckdose vor der Batterie

Eine smarte Steckdose vor dem Ladeeingang der Batterie (z. B. Shelly Plug) ist sehr nützlich und liefert gleich
mehrere Werte (Nummer 2 im [Schaubild](#was-gehört-wohin)):

| Wert der Steckdose | Feld | Bereich |
|---|---|---|
| Schalter | *Schalter Netzladen* | Batterie-Steuerung |
| Leistung (W) | *AC-Ladeleistung der Batterie* | Messung & Prognose → „Erweitert“ |
| Energie (kWh) | *Aus dem Netz geladene Energie* | Messung & Prognose → „Erweitert“ |

Die Leistung sorgt dafür, dass Netzladen nicht als Hausverbrauch gelernt wird, und hilft beim Schätzen des
Ladestands. Mit dem Energiezähler teilt die Integration die Ersparnis genau in „günstiges Netzladen“ und „PV“ auf.

> **Tipp:** Liefert die Steckdose keinen Energiezähler, legst du ihn mit dem Helfer *Integral* (Riemann-Summe) aus
> der Leistung an.

Die Energiezähler *Batterie geladene / entladene Energie* kommen dagegen von der Batterie selbst: Sie zählen
alles, was hinein- und herausgeht – auch PV.

### Modus-Auswahl

Viele Batterien und Wechselrichter haben einen Betriebsmodus, z. B. „Eigenverbrauch“, „Zwangsladen“ oder „Backup“.
Trägst du diese Auswahl im Bereich *Batterie-Steuerung* ein, fragt der nächste Schritt, welche Option zu welcher
Aktion gehört:

| Aktion der Integration | typische Option |
|---|---|
| Aus Netz laden | Zwangsladen, Netzladen, „Prioritize storage“ |
| Halten | Standby, Backup, Speichern – oder Eigenverbrauch, wenn eine Entladeleistung gesteuert wird |
| Entladen | Eigenverbrauch, „Prioritize supply“ |
| PV einspeisen | wie Entladen (oder leer lassen) |

Die Integration stellt den Modus dann passend zur geplanten Aktion um. Nimm für *Halten* keine Option, die das
Laden aus dem Netz erzwingt. Gibt es keine passende, lass das Feld leer: Nach dem Laden schaltet der Planer dann
zurück auf die Option für *Entladen*.

## Später ändern

Am einfachsten über die Seitenleiste: **Batterieplaner → Einstellungen** zeigt alle Felder auf einer Seite, nach
Themen geordnet (Batterie, Laden aus dem Netz, Entladen & Wechselrichter, Stromzähler & Verbrauch, PV & Prognose,
Strompreis, Strategie); jeder Bereich wird einzeln gespeichert. Alternativ: *Einstellungen → Geräte & Dienste →
Smart Battery Planner → Konfigurieren* öffnet ein Menü mit allen Bereichen. Bereich wählen, anpassen, zurück im
Menü **Speichern** wählen. **Anlage & Assistent** stellt die Fragen zur Anlage erneut und erkennt die Entitäten
neu. Selten benötigte Felder stehen im eingeklappten Abschnitt **„Erweitert“**, die Netzsignal-Einstellungen im
Bereich *Strategie* unter **„Optionen zum netzdienlichen Laden“**.

## Alle Felder

| Bereich | sichtbar | unter „Erweitert“ |
|---|---|---|
| **Batterie** | Ladestand-Sensor, nutzbare Kapazität, max. Lade- und Entladeleistung | min./max. Ladestand, Wirkungsgrad, gemessenen Wirkungsgrad verwenden, zweiter Ladestand-Sensor, Ladestand bei Ausfällen schätzen |
| **Strompreis** | Preisquelle: Tibber, Nord Pool oder Sensor mit Preisprognose-Attributen | Zusatzkosten und MwSt. (für reine Börsenpreise), Einspeisevergütung |
| **Steuerung** | Schalter und Leistung fürs Netzladen, Entladeleistung, Modus-Auswahl | Schalter Entladen, feste Leistung oder Nulleinspeisung, Mindestabstand zwischen Änderungen |
| **Messung & Prognose** | Netzleistung, Wechselrichter-Ausgang, PV-Erzeugung, Energiezähler geladen/entladen, PV-Prognose (eine oder mehrere), Anwesenheit | Einspeiseleistung, AC-Ladeleistung, Batterieleistung (Hybrid-Wechselrichter), Netz-Energiezähler, Faktor PV-Prognose, PV-Prognose automatisch anpassen, PV-Hinweis ab Abweichung pro Tag, Grundlast, Lernzeitraum, Anteil am Hausverbrauch, Zustände für lange Abwesenheit, Mindestdauer der Abwesenheit, Rückkehr |
| **Strategie** | Immer laden unter, Bei negativen Preisen voll laden, Netzdienliches PV-Laden | Mindest-Preisvorteil; Abschnitt „Optionen zum netzdienlichen Laden“: Netzsignal, Signal-Sensor, Reserve |

## Anwesenheit und Urlaub

Im Urlaub braucht das Haus nur die Grundlast (Kühlschrank, Router, Standby). Damit die Batterie dann nicht für den
gewohnten Verbrauch aus dem Netz lädt, kann die Integration eine **lange Abwesenheit** berücksichtigen: Sie plant
dann mit der *Grundlast* statt mit dem gelernten Verbrauch und lässt diese Zeit beim Lernen weg – nach dem Urlaub
stimmt die Prognose sofort wieder. **Kurze Abwesenheiten** (Einkaufen, Arbeit) ändern nichts: In dieser Zeit läuft
oft die Waschmaschine.

Einrichten unter *Konfigurieren → Messung & Prognose* (bzw. in der Seitenleiste unter *Einstellungen → Stromzähler
& Verbrauch*):

| Feld | Was eintragen |
|---|---|
| **Anwesenheit** | Eine Entität, die die Abwesenheit anzeigt – siehe unten. |
| **Zustände für lange Abwesenheit** *(Erweitert)* | Bei einem Helfer mit eigenen Zuständen: der Zustand der langen Abwesenheit, z. B. `lange Abwesenheit` – die Zustände des Helfers stehen zur Auswahl, sobald die *Anwesenheit* gespeichert ist. Dann gilt er sofort. |
| **Mindestdauer der Abwesenheit** *(Erweitert)* | Ohne eigene Zustände: so lange muss niemand zu Hause sein, Standard 24 h. |
| **Rückkehr** *(Erweitert, optional)* | Ein Datum/Uhrzeit-Helfer mit dem Zeitpunkt der Rückkehr (siehe unten). |

Geeignete Entitäten für **Anwesenheit**:

- **Ein Helfer „Präsenzstatus“** (Auswahl) mit Zuständen wie *Anwesend*, *kurze Abwesenheit*, *lange Abwesenheit*,
  den deine Automationen setzen – im Feld *Zustände für lange Abwesenheit* wählst du dann `lange Abwesenheit` aus.
- **Eine Personengruppe** oder einzelne **Person**: abwesend, wenn niemand zu Hause ist – zusammen mit der
  *Mindestdauer*.
- **Die Zone Home** (`zone.home`): abwesend, wenn 0 Personen zu Hause sind.
- **Ein Schalter „Urlaub“** (`input_boolean`): abwesend, solange er an ist.
- **Ein Präsenzmelder** (`binary_sensor` mit Geräteklasse *Anwesenheit* oder *Belegung*): abwesend bei „aus“.

Während einer langen Abwesenheit steht in der *Diagnose*, bis wann mit der Grundlast geplant wird; die Kachel
*Aktion* und die Karte *Energiefluss* zeigen „lange Abwesenheit“.

### Rückkehr-Helfer anlegen

Ohne Rückkehr-Helfer nimmt die Integration an, dass die Abwesenheit über den ganzen Plan anhält – bis sich die
Anwesenheit ändert. Mit einem Helfer plant sie bis zur Rückkehr mit der Grundlast und danach wieder mit dem
gewohnten Verbrauch. So wird die Batterie rechtzeitig und günstig vor deiner Rückkehr geladen.

1. *Einstellungen → Geräte & Dienste → Helfer → Helfer erstellen → Datum und/oder Uhrzeit*.
2. Name z. B. **Rückkehr**, Auswahl **Datum und Uhrzeit**, *Erstellen*.
3. In der Integration unter *Rückkehr* den neuen Helfer `input_datetime.ruckkehr` auswählen.
4. Vor dem Urlaub Datum und Uhrzeit der Rückkehr einstellen – z. B. als Kachel im Dashboard oder per
   Sprachassistent.

Ein Zeitpunkt in der Vergangenheit zählt nicht. Den Helfer musst du nach dem Urlaub also nicht zurücksetzen. Es
geht auch ein Sensor mit Zeitstempel, z. B. das Ende eines Urlaubs-Termins aus deinem Kalender.

## Entfernen

1. *Einstellungen → Geräte & Dienste →* „Smart Battery Planner“ → beim Eintrag Menü ⋮ → **Löschen**. Bei mehreren
   Batterien jeden Eintrag einzeln. Mit dem letzten verschwindet auch die Seite **Batterieplaner** aus der
   Seitenleiste. Gelernter Verbrauch, Ersparnis und Wirkungsgrad werden mit gelöscht.
2. Karten der Integration aus deinen Dashboards entfernen und Automationen anpassen, die Sensoren der Integration
   nutzen.
3. In HACS (ab Home Assistant 2026.11: *Einstellungen → Marketplace*) „Smart Battery Planner“ → Menü ⋮ →
   **Entfernen**, dann Home Assistant neu starten.

Beim Löschen schaltet die Integration das Laden aus dem Netz ab. Die Ausgangsleistung des Wechselrichters bleibt
auf dem zuletzt eingestellten Wert – stell sie bei Bedarf in der App des Herstellers oder in Home Assistant wieder
ein.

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
