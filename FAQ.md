# FAQ – Smart Battery Planner

Empfohlene Einstellungen für verbreitete Geräte und Antworten auf häufige Fragen.
Zurück zur [README](README.md).

- [Empfohlene Einstellungen](#empfohlene-einstellungen)
  - [EcoFlow PowerStream mit Delta/River](#ecoflow-powerstream-mit-deltariver-integration-ecoflow_cloud)
  - [Hybrid-Wechselrichter mit Batterie](#hybrid-wechselrichter-mit-batterie)
  - [Nur Empfehlungen, eigene Automationen](#nur-empfehlungen-eigene-automationen)
- [Häufige Fragen](#häufige-fragen)

---

## Empfohlene Einstellungen

Die Integration ist herstellerneutral. Die folgenden Beispiele zeigen, welche Art von Entität in
welches Feld gehört; Geräte anderer Hersteller richtest du nach demselben Muster ein.

### EcoFlow PowerStream mit Delta/River (Integration `ecoflow_cloud`)

**Batterie**

| Feld | Entität |
|---|---|
| Batterie-Ladestand | *Main Battery Level* der Delta/River |
| Zweiter Ladestand-Sensor | *Battery Charge* des PowerStream |
| Ladestand bei Ausfällen schätzen | an |

Die Delta/River verliert gelegentlich die Cloud-Verbindung und lässt dann ihren alten Wert stehen. Mit
dem PowerStream als zweitem Sensor nutzt die Integration den jeweils zuletzt gemeldeten Wert; nachts,
wenn auch der PowerStream offline ist (er meldet dann 0), schreibt sie den Ladestand aus den
Steckdosen-Messungen fort.

**Batterie-Steuerung**

| Feld | Entität | Wirkung |
|---|---|---|
| Schalter Netzladen | smarte Steckdose vor dem AC-Eingang der Delta/River | Netzladen ein/aus |
| Ladeleistung Netzladen | *AC Charging Power* der Delta/River | Ladeleistung beim Netzladen |
| Entladeleistung | *Custom Load Power* des PowerStream | Abgabe ins Haus |
| Art der Entladeleistung | *Stromzähler folgen (Nulleinspeisung)* | Abgabe folgt dem Verbrauch |
| Modus-Auswahl | *Power supply mode* des PowerStream | Speichern oder Abgeben |
| Mindestabstand zwischen Änderungen | 30 s | schont die EcoFlow-Cloud |

**Modus-Optionen zuordnen** (*Power supply mode*)

| Aktion | Option |
|---|---|
| Aus Netz laden | *Prioritize power storage* |
| Halten | *Prioritize power supply* |
| Entladen | *Prioritize power supply* |
| PV einspeisen | *Prioritize power supply* (oder leer) |

So arbeiten die beiden Steuerelemente zusammen: Im Modus *Prioritize power supply* gibt der
PowerStream die eingestellte *Custom Load Power* ab – zuerst aus PV, dann aus dem Akku. Beim
**Halten** setzt die Integration diese Leistung auf höchstens die aktuelle PV-Leistung (nachts 0 W):
Die Sonne versorgt das Haus, der Überschuss lädt den Akku, und die gespeicherte Energie bleibt für
später. Beim **Netzladen** speichert *Prioritize power storage* die Energie in der Batterie.

**Messung & Prognose**

| Feld | Entität |
|---|---|
| Netzleistung | Leistung am Hauptzähler, positiv = Bezug, negativ = Einspeisung (z. B. Shelly 3EM) |
| Wechselrichter-Ausgangsleistung | Ausgangsleistung des PowerStream (z. B. über eine Mess-Steckdose) |
| AC-Ladeleistung der Batterie | Leistung der Steckdose vor dem AC-Eingang der Delta/River |
| Batterie geladene / entladene Energie | *Cumulative Energy Charge* / *Discharge* der Delta/River |
| PV-Erzeugung | *Solar 1 Watts* + *Solar 2 Watts* des PowerStream |
| PV-Prognose | Forecast.Solar-Eintrag der Balkonmodule |

> **Tipp:** Neue Einstellungen zuerst einen Tag im Modus **„Nur empfehlen“** beobachten (Karte und
> Sensor „Aktion“), dann auf **„Automatisch“** stellen.

### Hybrid-Wechselrichter mit Batterie

| Feld | typische Entität |
|---|---|
| Ladestand | Batterie-SoC des Wechselrichters |
| Schalter Netzladen bzw. Ladeleistung | „Grid charge“-Schalter bzw. Ladeleistungs-Zahl |
| Entladeleistung | Entlade- oder Einspeiselimit |
| Modus-Auswahl | Betriebsmodus (z. B. „Self use“, „Force charge“, „Backup“) |

Zuordnung der Modus-Optionen: *Aus Netz laden* → Zwangsladen bzw. Netzladen, *Entladen* →
Eigenverbrauch, *Halten* → Backup/Speichern – oder Eigenverbrauch, wenn eine Entladeleistung
gesteuert wird. Für reine Börsenpreise (Nord Pool) im Schritt *Strompreis* Zusatzkosten und MwSt.
eintragen.

### Nur Empfehlungen, eigene Automationen

Schritt *Steuerung* leer lassen, Modus **„Nur empfehlen“** wählen und die Binärsensoren
**„Aus Netz laden“** und **„Entladen erlaubt“** in eigenen Automationen verwenden.

---

## Häufige Fragen

### Die Karte fehlt nach einem Update

Nach jedem Update **Home Assistant neu starten** – erst dann lädt die neue Version und meldet die
Karte an. Danach bei Bedarf in der App den Frontend-Cache zurücksetzen (Einstellungen → Companion
App → Debugging) bzw. den Browser neu laden.

### Die Karte zeigt „Noch kein Plan vorhanden“

Der Grund steht in Klammern dahinter:

- **(no_prices):** Die Preisquelle liefert gerade keine Preise – Preisintegration prüfen.
- **(soc_unavailable):** Kein aktueller Ladestand und keine Schätzung möglich – siehe
  [Meine Batterie verliert regelmäßig die Verbindung](#meine-batterie-verliert-regelmäßig-die-verbindung).

Kurze Aussetzer überbrückt die Integration mit dem letzten bekannten Ladestand; sobald der Sensor
wieder einen Wert liefert, wird sofort neu geplant. Die Karte nutzt den Sensor **„Aktion“** der
Integration – ist ein anderer Sensor desselben Geräts gewählt, findet sie ihn selbst.

### Meine Batterie verliert regelmäßig die Verbindung

Drei Bausteine sorgen dafür, dass die Planung weiterläuft:

1. **Zweiter Ladestand-Sensor** (Schritt *Batterie*), z. B. der Ladestand aus Sicht des
   Wechselrichters. Liefern beide einen Wert, gilt der **zuletzt gemeldete** – ein Cloud-Gerät, das
   nach einem Verbindungsabbruch seinen alten Wert stehen lässt, fällt so auf. Ein Wert von 0 vom
   zweiten Sensor gilt als „offline“.
2. **Ladestand bei Ausfällen schätzen** (Schritt *Batterie*): Fehlt jeder aktuelle Wert, schreibt die
   Integration den Ladestand bis zu 12 Stunden aus den gemessenen Leistungen fort – AC-Ladeleistung
   der Batterie, Wechselrichter-Ausgang und PV-Erzeugung (Schritt *Messung & Prognose*). Lokal messende
   Sensoren wie smarte Steckdosen eignen sich dafür besonders. Sobald wieder ein echter Wert kommt,
   wird abgeglichen und sofort neu geplant.
3. **Veraltete Werte erkennen:** Wurde ein Wert länger als 30 Minuten nicht gemeldet und zeigt die
   Energiebilanz inzwischen eine deutliche Änderung, nutzt die Integration die Schätzung.

Der Status steht im Attribut `status` des Sensors „Aktion“: `soc_fallback` (zweiter Sensor),
`soc_estimated` (geschätzt), `soc_stale` (letzter Wert, kurz überbrückt).

> **Tipp:** Für Dashboards lässt sich ein kombinierter Ladestand auch als Template-Helfer bauen
> (erster Sensor, sonst zweiter, sonst letzter Wert – bei zwei gültigen Werten der zuletzt gemeldete
> über `last_reported`).

### Wann und wie oft wird geplant?

Alle 5 Minuten, zu jedem Viertelstundenwechsel und sofort, wenn der Ladestand nach einem Aussetzer
wieder vorliegt. Neue Preise (bei Tibber meist ab ca. 13 Uhr für den Folgetag) fließen automatisch
ein.

### Was bedeutet der „Lade-Schwellenpreis“?

Bis zu diesem Strompreis lohnt es sich **gerade jetzt**, eine zusätzliche kWh in die Batterie zu
laden. Er ergibt sich aus dem Plan: was eine weitere kWh im Akku später an teurem Netzstrom ersetzt,
abzüglich Verlusten und Mindest-Preisvorteil. Er ändert sich mit Ladestand, Preisen und PV-Prognose.

### Warum lädt die Batterie nicht, obwohl der Preis unter dem Lade-Schwellenpreis liegt?

Der Schwellenpreis sagt, dass sich die *nächste* kWh lohnt – der Plan wählt aber den *günstigsten*
Zeitpunkt. Liegen später noch günstigere Abschnitte, wird dort geladen. Den geplanten Zeitpunkt
zeigen der Sensor „Nächstes Netzladen“ und die Karte.

### Was zeigt die rechte Achse der Karte (kW)?

Die Leistung von **PV-Prognose** und **Verbrauch**. Sie skaliert sich auf deren Höchstwert. Die
Batterie erscheint als **Ladestand in %** (lila Linie); 100 % entsprechen der eingetragenen
nutzbaren Kapazität.

### Die Verbrauchsprognose wirkt unpassend

Der Hausverbrauch wird gelernt als *Netzleistung + Wechselrichter-Ausgangsleistung −
AC-Ladeleistung der Batterie*. Damit die Rechnung stimmt:

- Die **Netzleistung** misst den ganzen Haushalt am Hauptzähler und wird bei Einspeisung negativ –
  oder Bezug und Einspeisung stehen als zwei Sensoren in *Netzleistung* und *Einspeiseleistung*.
- Bei **Wechselrichter-Ausgangsleistung** stehen alle Wechselrichter, die ins Haus speisen.
- Bei **AC-Ladeleistung** steht, was Batterien aus der Steckdose ziehen.

Die Prognose nutzt die Langzeitstatistik der letzten 28 Tage (einstellbar) und wird täglich neu
berechnet.

### Bei negativen Börsenpreisen wird nicht geladen

Die Option „Bei negativen Preisen voll laden“ richtet sich nach dem **Preis, den die Integration
erhält**. Endkundenpreise inklusive Netzentgelten und Steuern (z. B. Tibber) bleiben meist positiv,
auch wenn der Börsenpreis negativ ist. Für „besonders günstig“ eignet sich die Schwelle **„Immer
laden unter“** (Schritt *Strategie*).

### Wie ändere ich Einstellungen später?

*Einstellungen → Geräte & Dienste → Smart Battery Planner → Konfigurieren* öffnet ein Menü mit allen
Bereichen. Bereich wählen, anpassen, zurück im Menü **Speichern** wählen.
Selten benötigte Felder stehen in jedem Bereich im eingeklappten Abschnitt **„Erweitert“**, die
Netzsignal-Einstellungen im Bereich *Strategie* unter **„Netzdienliches Laden“**.

### Ich habe mehrere Batterien an einem Zähler

Für jedes System eine eigene Instanz anlegen und den **Anteil am Hausverbrauch** aufteilen (z. B. je
50 %); Details in der [README](README.md#mehrere-batterien--systeme).
