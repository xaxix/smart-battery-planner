# Haushaltsgeräte und Großverbraucher

[English](../en/appliances.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

**Inhalt:** [Gerät anlegen](#gerät-anlegen) · [Gerät starten lassen](#gerät-starten-lassen) · [Waschen und
Trocknen](#waschen-und-trocknen-zusammen-planen) · [Eigene Automationen](#eigene-automationen) ·
[Großverbraucher](#großverbraucher) · [evcc](#evcc)

## Haushaltsgeräte

Für Waschmaschine, Trockner oder Geschirrspüler findet die Integration die **günstigste Startzeit** und rechnet
den Lauf in den Batterieplan ein. Strompreise, PV-Prognose und Batterie werden dabei zusammen gerechnet – ein Lauf
mit Sonne oder mit billig geladener Batterie kann günstiger sein als der mit dem niedrigsten Strompreis. Gestartet
wird das Gerät von einer Automation in Home Assistant. Dafür gibt es fertige Vorlagen, *Blueprints* genannt.

So gehst du vor:

1. [Gerät anlegen](#gerät-anlegen) – der Planer lernt Verbrauch und Dauer.
2. [Gerät starten lassen](#gerät-starten-lassen) – mit der passenden Vorlage. Ohne diesen Schritt zeigt dir der Planer
   nur, was dein Gerät verbraucht.

### Gerät anlegen

*Einstellungen → Geräte & Dienste → Smart Battery Planner → Gerät hinzufügen* und das Gerät auswählen. Bei Miele
und Home Connect erkennt die Integration die passenden Sensoren selbst, bei anderen wählst du sie aus.

| Feld | Bedeutung |
|---|---|
| **Verbrauch pro Lauf** / **Dauer pro Lauf** | Gelten bis zum ersten gemessenen Lauf. Meldet das Gerät keinen Energieverbrauch, gilt der Verbrauch dauerhaft. |
| **Status** | Sensor, der anzeigt, ob das Gerät läuft. Ein Gerät ohne WLAN hat keinen: Lass das Feld leer, dann gelten der Verbrauch und die Dauer, die du einträgst. Sonst gilt: Daran erkennt die Integration, wann ein Lauf beginnt und endet. |
| **Programm** | Verbrauch und Dauer werden je Programm gelernt, aus den letzten fünf Läufen. Einzelne Ausreißer zählen kaum. |
| **Energieverbrauch** | Zähler des Geräts oder seiner Mess-Steckdose (kWh oder Wh). |
| **Restzeit oder Ende** | Damit ist die Dauer schon vor dem ersten Lauf bekannt. |
| **Danach läuft** | Optional: das Gerät, das meistens direkt danach läuft, z. B. der Trockner nach der Waschmaschine. Erscheint, sobald ein zweites Gerät angelegt ist. |

Jedes Gerät bekommt zwei Sensoren: **Geplanter Start** und **Verbrauch pro Lauf** (mit den gelernten Werten je
Programm).

> **Tipp:** Verbrauch und Dauer lernt die Integration mit jedem Lauf. Bei Miele ist der Sensor *Energieverbrauch*
> anfangs deaktiviert – schalte ihn beim Gerät ein, **bevor** du es anlegst. Meldet dein Gerät keinen Verbrauch
> (z. B. über Home Connect), wähle beim Anlegen unter *Energieverbrauch* den Zähler seiner Mess-Steckdose; sonst
> gilt der eingetragene Wert.

### Startvorwahl am Gerät

Stellst du den Start bei Miele oder Home Connect am Gerät oder in der App ein, erkennt die Integration das und rechnet
den Lauf in den Batterieplan ein. Bei Miele heißt die Funktion *SmartStart*, dort ist es der späteste Start; plant
eine Automation einen früheren, gilt dieser.

### Gerät starten lassen

Ein *Blueprint* ist eine fertige Vorlage für eine Automation, du füllst nur noch ein paar Felder aus:

1. In der Tabelle unten bei deinem Gerät auf *Blueprint importieren* klicken und den Import bestätigen.
2. Unter *Einstellungen → Automationen & Szenen → Blueprints* bei „Smart Battery Planner“ auf *Automation erstellen* klicken.
3. Die Felder ausfüllen (siehe unten) und speichern.

**Woran merke ich, dass es klappt?** Sobald das Gerät eingeplant ist, steht unter *Batterieplaner → Geräte* seine
geplante Startzeit. Dieselben Vorlagen findest du auch dort.

| Gerät | Blueprint |
|---|---|
| **Miele** (SmartStart bzw. Startvorwahl) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fmiele.yaml) |
| **Bosch, Siemens, Neff, Gaggenau** (Home Connect) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fhome_connect.yaml) |
| **Alle anderen** – du legst selbst fest, wie dein Gerät startet | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fany_appliance.yaml) |

**Miele:** *Status*, *Start* (die Startzeit) und den *Start-Knopf* deines Geräts auswählen. Alle drei legt die
Miele-Integration an. Danach stellst du am Gerät wie gewohnt SmartStart mit dem spätesten Start ein und erlaubst den
Fernstart. Sobald das Gerät auf den Start wartet, sucht die Automation in diesem Zeitfenster die günstigste Zeit. Alle
30 Minuten rechnet sie neu, falls sich Preise oder Sonne ändern, und sofort, wenn du das Zeitfenster am Gerät änderst.
Fällt die Verbindung aus, startet das Gerät von selbst zur eingestellten Zeit.

**Home Connect:** *Betriebszustand* auswählen und wann das Gerät spätestens fertig sein soll. Dann gibt es zwei
Wege, einzeln oder zusammen:

- **Mit einem Tastendruck:** Als *Auslöser* zum Beispiel einen Taster wählen. Eingeplant wird dein
  *Standardprogramm* (vorbelegt: Eco 50 °C); am Gerät musst du nichts auswählen.
- **Direkt am Gerät:** *Nach dem Einschalten einplanen* aktivieren, dazu *Ausgewähltes Programm* und
  *Einschalter*. Gerät einschalten, Programm auswählen und stehen lassen: Nach 5 Minuten wird es eingeplant.

Soll ein Programm sofort laufen, startest du es wie gewohnt am Gerät. Das Gerät bekommt die Startvorwahl sofort
und startet selbst, auch wenn Home Assistant dann gerade nicht läuft. Am Gerät muss der Fernstart erlaubt sein.

**Andere Geräte:** Unter *So startet mein Gerät* wählst du, was Home Assistant dafür schalten soll, zum Beispiel einen
Knopf oder Schalter. Eine smarte Steckdose genügt nur, wenn dein Gerät nach dem Einschalten von selbst weiterläuft.
Probier es aus: Programm starten, Steckdose aus- und wieder einschalten. Gibst du den *Status* an, wiederholt die
Automation den Start, falls sich nichts tut.

Unter *Bei Problemen* kannst du dir eine Nachricht schicken lassen. Trage dort als Text `{{ problem }}` ein, dann
steht in der Nachricht, was nicht geklappt hat. Automationen, die deine Geräte bisher gestartet haben, schaltest du
aus – sonst starten beide.

> **Tipp:** Blueprints werden getrennt von der Integration aktualisiert. Die neueste Fassung holst du dir, indem
> du den Blueprint in der Blueprint-Übersicht von Home Assistant erneut importierst. Deine Automationen und
> Eingaben bleiben erhalten.

### Waschen und Trocknen zusammen planen

*Danach läuft* wählst du in der Seitenleiste unter **Batterieplaner → Geräte** oder über *Gerät ändern*. Damit
sucht die Integration die Startzeit, zu der beide Läufe zusammen am günstigsten sind. Der späteste Start gilt
weiter für das erste Gerät. Das zweite startest du wie gewohnt selbst. Bis dahin rechnet die Batterie seinen Lauf
als „voraussichtlich“ mit ein; startet es nicht binnen zwei Stunden, entfällt er.

### Eigene Automationen

*Für Fortgeschrittene.* Die Aktion `smart_battery_planner.best_start` liefert die beste Startzeit als Antwort:

| Parameter | Bedeutung |
|---|---|
| `appliance` | Das angelegte Gerät. Ohne Gerät `duration` und `energy` angeben. |
| `latest_start` / `latest_end` | Spätester Start bzw. spätestens fertig. Ohne Grenze gelten die nächsten 24 Stunden. |
| `reserve` | `true`: Der Lauf wird in den Batterieplan eingerechnet. Startet das Gerät nicht binnen 30 Minuten nach der geplanten Zeit, verfällt er. |
| `program`, `duration`, `energy` | Lauf genauer angeben (min, kWh). Standard: gewähltes Programm, gelernte Werte. |
| `config_entry_id` | Nur ohne Gerät und bei mehreren Instanzen nötig. |

Die Antwort enthält `start`, `end`, `delay_seconds` (Sekunden bis zum Start), `cost` und `cost_now` (Kosten des
Laufs zur besten Zeit bzw. sofort), `savings`, `energy_kwh`, `duration_minutes`, `energy_source` (`learned`,
`learned_other`, `configured` oder `given`), `deadline_met` und `prices_until`. Ist beim Gerät *Danach läuft*
eingestellt, gelten die Kosten für beide Läufe, und `follow_up` nennt `name`, `start`, `end` und `energy_kwh` des
zweiten. Gesucht wird nur, soweit Strompreise bekannt sind; die für morgen kommen meist gegen 13 Uhr.

### Weitere Hersteller

*Für Entwickler.* Eine Zeile in
[`appliance_profiles.py`](../../custom_components/smart_battery_planner/appliance_profiles.py) genügt, damit die
Sensoren weiterer Geräte erkannt werden. Wie du einen eigenen Blueprint beiträgst, steht
[hier](../../blueprints/README.md).

## Großverbraucher

Wärmepumpe, Wallbox und andere große Verbraucher sagt die Integration getrennt vom übrigen Haushalt vorher. So
reicht die Batterie auch an kalten Tagen für die teuren Stunden, und ein ladendes Auto bringt den gelernten
Hausverbrauch nicht durcheinander. Gesteuert werden diese Verbraucher nicht.

**Anlegen:** *Einstellungen → Geräte & Dienste → Smart Battery Planner → Großverbraucher hinzufügen*, die *Art*
und möglichst das *Gerät* auswählen. Passende Sensoren werden vorausgefüllt.

| Art | So wird vorhergesagt | Felder |
|---|---|---|
| **Wärmepumpe** | Verbrauch je Tag nach der Außentemperatur, verteilt auf die üblichen Stunden | *Leistung*, *Wetterdienst*, optional *Außentemperatur* (eigener Außenfühler) |
| **Wallbox** | nur, solange das Auto lädt oder das Laden geplant ist | *Leistung*, *Batterie nicht ins Auto entladen*, optional *Geplanter Ladebeginn*, *Geplantes Ladeende*, *Restenergie* |
| **Anderer Verbraucher** | zu den üblichen Tageszeiten | *Leistung* |

Der Stromzähler, den du beim Planer eingetragen hast, muss den Verbraucher mitmessen. Wird deine Wärmepumpe über einen
eigenen Zähler des Stromanbieters abgerechnet, trage sie nicht ein. Eine Mess-Steckdose oder ein Leistungssensor am
Gerät ist dagegen nötig, für das Feld *Leistung*. Nach etwa einer Woche mit Messwerten wird er getrennt vorhergesagt,
vorher gehört er zum gelernten Hausverbrauch. Die Wärmepumpe braucht außerdem mindestens 7 Tage mit unterschiedlichen
Temperaturen. Mit einem eigenen Außenfühler nutzt die Integration dafür auch die gespeicherten Werte der vergangenen
Monate.

**Batterie und Auto:** Mit *Batterie nicht ins Auto entladen* (Standard: an) versorgt die Batterie nur das übrige
Haus, solange das Auto lädt. Lässt sich ihre Entladeleistung nicht einstellen, gibt sie in dieser Zeit gar keinen Strom
ab.

### evcc

*Nur wichtig, wenn du ein Elektroauto hast.* [evcc](https://evcc.io) ist ein eigenes Programm, das Elektroautos
günstig und mit Sonnenstrom lädt. Wir empfehlen es für das Laden des Autos. Die Aufteilung ist klar: **evcc steuert
das Auto, der Batterieplaner die Hausbatterie.**

1. evcc einrichten und in HACS die Integration *evcc* ([ha-evcc](https://github.com/marq24/ha-evcc)) installieren.
2. In Home Assistant beim Ladepunkt (so nennt evcc die Wallbox) die Sensoren **Plan: Start (erwartet)** und **Plan:
   Ende (erwartet)** aktivieren. Sie sind anfangs deaktiviert: Sensor anklicken → Zahnrad → *Aktiviert*.
3. Beim Batterieplaner *Großverbraucher hinzufügen → Wallbox* wählen und als *Gerät* deinen Ladepunkt aus evcc.
   Leistung, geplanter Ladebeginn, geplantes Ladeende und Restenergie werden dann ausgefüllt.
4. In evcc die Steuerung der Hausbatterie ausschalten (Entladesperre, Netzladen, Optimierer). Sonst arbeiten beide
   gegeneinander. Die Diagnose weist darauf hin, wenn sie noch an ist.

Legst du in evcc einen Ladeplan an, rechnet der Batterieplaner das Laden mit ein. Ziel-Ladestand und Akkugröße
gibst du nur in evcc an: Sie stecken schon in Start und Ende des Plans. Die Energie ergibt sich daraus mit der
höchsten gemessenen Ladeleistung.

Hast du die Wallbox schon angelegt, trägst du die beiden Sensoren über *Großverbraucher ändern* bei *Geplanter Ladebeginn*
und *Geplantes Ladeende* nach.
