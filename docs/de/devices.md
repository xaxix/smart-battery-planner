# Empfohlene Einstellungen

[English](../en/devices.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Die folgenden Beispiele zeigen, welcher Sensor oder Schalter deines Geräts in welches Feld gehört. Geräte anderer
Hersteller richtest du nach demselben Muster ein. Dein Gerät fehlt? Fang mit
[Andere Batterien](#andere-batterien) an.

**Wo sind die Felder?** In der Seitenleiste unter *Batterieplaner → Geräte* beim jeweiligen Gerät, siehe [Alle
Felder](setup.md#alle-felder). Bei der ersten Einrichtung stehen sie zusammen im Schritt *Messung & Steuerung*. Wie
deine Sensoren heißen, siehst du unter *Einstellungen → Geräte & Dienste* beim Gerät. Mit *Modus-Auswahl* ist immer
der Betriebsmodus deiner Batterie gemeint, nicht der Modus des Planers. Wörter wie *Halten* oder *Nulleinspeisung*
sind bei den [Begriffen](setup.md#begriffe) erklärt.

**Inhalt:** [EcoFlow PowerStream mit Delta/River](#ecoflow-powerstream-mit-deltariver) ·
[Hybrid-Wechselrichter](#hybrid-wechselrichter-mit-batterie) · [Andere Batterien](#andere-batterien) · [Nur
Empfehlungen](#nur-empfehlungen-eigene-automationen) · [Cloud-Batterien](#cloud-batterien) · [Solarstrom beim
Halten](#solarstrom-beim-halten) · [Dein Gerät ergänzen](#dein-gerät-ergänzen)

## EcoFlow PowerStream mit Delta/River

Batterie und Wechselrichter kommen über die Integration `ecoflow_cloud` nach Home Assistant. Die beiden
Mess-Steckdosen sind nicht Pflicht, machen Steuerung und Messung aber deutlich besser. Diese Installation zeigt auch
das [Schaubild zur Einrichtung](setup.md#was-gehört-wohin).

**Antworten im Assistenten:** *Powerstation oder Akku mit Mikro-Wechselrichter*, Integration der Batterie *EcoFlow
Cloud*, Integration des Stromzählers z. B. *Shelly*, Mess-Steckdose vor der Batterie und Mess-Steckdose am
Wechselrichter auswählen. Danach sind die Felder unten vorbelegt.

**Batterie**

| Feld | Entität |
|---|---|
| Batterie-Ladestand | *Main Battery Level* der Delta/River |
| Zweiter Ladestand-Sensor | *Battery Charge* des PowerStream |
| Ladestand bei Ausfällen schätzen | an |
| Minimaler Ladestand | 0 % – in der EcoFlow-App ebenfalls 0 % (siehe unten) |
| Batterie bei Verbindungsverlust aufwecken | an (schaltet die Delta/River bei 0 % wieder ein) |

Die Delta/River verliert gelegentlich die Cloud-Verbindung und lässt dann ihren alten Wert stehen. Mit dem
PowerStream als zweitem Sensor nutzt die Integration den Wert der Delta/River, solange diese meldet, und springt
auf den PowerStream, wenn die Delta/River länger als 30 Minuten schweigt; nachts, wenn auch der PowerStream
offline ist (er meldet dann 0), rechnet sie den Ladestand aus den Steckdosen-Messungen weiter.

**Warum 0 % als minimaler Ladestand?** Eine Delta/River, die ihre Cloud-Verbindung verloren hat, findet oft erst
wieder ins WLAN, wenn sie sich einmal ganz abschaltet und neu startet. Mit einem minimalen Ladestand (z. B. 5 %)
bleibt sie eingeschaltet, aber offline – und kommt nicht zurück. Bei 0 % läuft sie leer, schaltet sich ab, und
*Batterie bei Verbindungsverlust aufwecken* startet sie samt WLAN neu, indem es für 20 Sekunden das Laden einschaltet.

**Steuern** (*Batterieplaner → Geräte → Batterie* und *→ Wechselrichter*)

| Gerät | Feld | Entität | Wirkung |
|---|---|---|---|
| Batterie | Schalter Netzladen | smarte Steckdose vor dem AC-Eingang der Delta/River | Netzladen ein/aus |
| Batterie | Ladeleistung Netzladen | *AC Charging Power* der Delta/River | Ladeleistung beim Netzladen |
| Wechselrichter | Wie wird der Wechselrichter gesteuert? | *Betriebsmodus umschalten* | blendet die *Modus-Auswahl* ein |
| Wechselrichter | Entladeleistung | *Custom Load Power* des PowerStream | Abgabe ins Haus |
| Wechselrichter | Modus-Auswahl | *Power supply mode* des PowerStream | Speichern oder Abgeben |
| Wechselrichter | Art der Entladeleistung *(Erweiterte Einstellungen)* | *Stromzähler folgen (Nulleinspeisung)* | Abgabe folgt dem Verbrauch |
| Wechselrichter | Mindestabstand zwischen Änderungen *(Erweiterte Einstellungen)* | 30 s | schont die EcoFlow-Cloud |

> **Tipp:** In der EcoFlow-App beim PowerStream die Verknüpfung mit einem Smartmeter aufheben. Sonst regelt der
> PowerStream die Abgabe selbst nach dem Zähler und überschreibt die Leistung, die die Integration setzt.

**Modus-Optionen zuordnen** (*Power supply mode*)

| Aktion | Option |
|---|---|
| Aus Netz laden | *Prioritize power storage* |
| Halten (Batterie gibt nichts ab) | *Prioritize power supply* |
| Entladen | *Prioritize power supply* |
| PV einspeisen | *Prioritize power supply* (oder leer) |

So arbeiten die beiden Steuerelemente zusammen: Im Modus *Prioritize power supply* gibt der PowerStream die
eingestellte *Custom Load Power* ab – zuerst aus PV, dann aus dem Akku. Beim **Halten** setzt die Integration
diese Leistung auf höchstens die aktuelle PV-Leistung (nachts 0 W): Die Sonne versorgt das Haus, der Überschuss
lädt den Akku, und die gespeicherte Energie bleibt für später. Beim **Netzladen** speichert *Prioritize power
storage* die Energie in der Batterie.

**Messen** (*Batterieplaner → Geräte*)

| Gerät | Feld | Entität |
|---|---|---|
| Stromzähler | Netzleistung | Leistung am Hauptzähler (z. B. Shelly 3EM) |
| Wechselrichter | Wechselrichter-Ausgangsleistung | *Inverter Output Watts* des PowerStream oder eine Mess-Steckdose am PowerStream – der Sensor sollte schon länger Werte liefern (siehe *Diagnose → Verlauf für das Lernen*) |
| Batterie | AC-Ladeleistung der Batterie | Leistung der Steckdose vor dem AC-Eingang der Delta/River |
| Batterie | Aus dem Netz geladene Energie *(Erweiterte Einstellungen)* | Energiezähler derselben Steckdose |
| Batterie | Batterie geladene / entladene Energie *(Erweiterte Einstellungen)* | *Cumulative Energy Charge* / *Discharge* der Delta/River |
| PV-Anlage | PV-Erzeugung | *Solar 1 Watts* und *Solar 2 Watts* des PowerStream (beide auswählen, sie werden addiert) |
| PV-Anlage | PV-Prognose | Forecast.Solar-Eintrag der Balkonmodule |

## Hybrid-Wechselrichter mit Batterie

Bei einem Hybrid-Wechselrichter hängen Solarmodule und Batterie am selben, fest eingebauten Gerät.

| Feld | typische Entität |
|---|---|
| Ladestand | Ladestand der Batterie in Prozent (oft „SoC“) |
| Schalter Netzladen bzw. Ladeleistung | „Grid charge“-Schalter bzw. Ladeleistungs-Zahl |
| Entladeleistung | wie viel die Batterie höchstens abgeben darf (z. B. Huawei „Maximale Entladeleistung“) |
| Modus-Auswahl | Betriebsmodus (z. B. „Self use“, „Force charge“, „Backup“) |
| Batterieleistung (Hybrid-Wechselrichter) *(Geräte → Wechselrichter → Erweiterte Einstellungen)* | Lade-/Entladeleistung der Batterie (z. B. Sungrow „Battery power“) |
| Wechselrichter-Ausgangsleistung | nur die PV-Leistung der Wechselrichter, ohne Batterie |
| PV-Erzeugung | dieselbe PV-Leistung (bzw. DC-Leistung der Module) |

Bei Hybrid-Wechselrichtern steckt die Batterie nicht in einer eigenen Mess-Steckdose. Damit Hausverbrauch, Karte
„Energiefluss“, Ladestand-Schätzung und Bilanz das Laden und Entladen sehen, die **Batterieleistung** eintragen. Hat
dein Wechselrichter einen eigenen „Grid charge“-Schalter, wähle unter *Batterieplaner → Geräte → Batterie* bei *Wie
wird die Batterie aus dem Netz geladen?* die Antwort *Eigener Schalter oder Ladeleistung*, sonst siehst du das Feld
dafür nicht.

Schau abends nach, wenn die Batterie das Haus versorgt: Zeigt der Sensor dann ein Minus, schalte **Batterieleistung
negativ beim Entladen** ein. Weitere Wechselrichter (auch Mikrowechselrichter) legst du als eigenes Gerät an, siehe
[Später ändern](setup.md#später-ändern).

Trage bei **Entladeleistung** am besten eine Einstellung ein, die nur die Batterie begrenzt. Beim *Halten* (die
Batterie gibt nichts ab und spart ihren Strom für später auf) stellt der Planer sie auf 0 W. Der Solarstrom fließt
trotzdem weiter ins Haus. Gibt es nur eine Grenze für den ganzen Wechselrichter, beantworte die Frage unter
[Solarstrom beim Halten](#solarstrom-beim-halten) mit *Ja*.

Zuordnung der Modus-Optionen: *Aus Netz laden* → Zwangsladen bzw. Netzladen, *Entladen* → Eigenverbrauch. Hast du das
Feld *Entladeleistung* ausgefüllt, wähle auch bei *Halten* Eigenverbrauch. Ist es leer, wähle dort Backup oder
Speichern.

## Andere Batterien

| Feld | Was du suchst | Pflicht? |
|---|---|---|
| Batterie-Ladestand | Sensor in %, oft „Ladestand“, „Battery level“ oder „SoC“ | ja |
| Schalter Netzladen | Schalter „Laden“ der Batterie oder eine smarte Steckdose vor dem Ladekabel (nicht, wenn die Batterie über dasselbe Kabel das Haus versorgt) | nur zum Steuern |
| Entladeleistung | einstellbare Zahl in W, oft „Output“, „Einspeiseleistung“ oder „Load Power“ | nur zum Steuern |
| Modus-Auswahl | Auswahlliste mit Betriebsarten wie „Eigenverbrauch“ | nur wenn vorhanden |
| Netzleistung | Leistung in W am Hauptzähler | empfohlen |
| Wechselrichter-Ausgangsleistung | Leistung in W, die ins Haus geht; vom Wechselrichter oder einer Mess-Steckdose | empfohlen |
| Batterie geladene / entladene Energie | zwei Zähler in kWh, die nur steigen | empfohlen für die Ersparnis |

Findest du nichts zum Steuern, wähle [nur Empfehlungen](#nur-empfehlungen-eigene-automationen).

## Solarstrom beim Halten

Beim *Halten* gibt die Batterie nichts ab und spart ihren Strom für später auf. Dafür verstellt der Planer die
*Entladeleistung*. Was er dort einstellen muss, hängt davon ab, ob dein Solarstrom durch denselben Regler läuft.
Deshalb gibt es bei jeder PV-Anlage die Frage **„Begrenzt die Entladeleistung auch diesen Solarstrom?“**:

| Antwort | Passt, wenn … | Beim Halten |
|---|---|---|
| *Ja, auch diesen Solarstrom* | die Module an dem Gerät hängen, das der Planer steuert, und es insgesamt nur so viel abgibt, wie eingestellt ist. Beispiel: Module und Powerstation am EcoFlow PowerStream | lässt der Planer so viel durch, wie die Module gerade erzeugen |
| *Nein, nur die Batterie* | die Module einen eigenen Wechselrichter haben oder der Regler nur die Batterie begrenzt, wie bei den meisten Hybrid-Wechselrichtern | stellt der Planer 0 W ein, der Solarstrom kommt trotzdem ins Haus |
| *Weiß ich nicht / automatisch erkennen* | du unsicher bist | erkennt der Planer es selbst, wenn er kann. Sonst rechnet er mit *Ja* |

**Musst du etwas tun?** Meist nicht. In diesen Fällen erkennt der Planer die Antwort selbst:

- Als Bauart ist ein Hybrid-Wechselrichter eingestellt: *Nein*.
- Als Bauart ist eine Powerstation mit Mikro-Wechselrichter eingestellt, und es gibt nur eine PV-Anlage: *Ja*.
- Die Sensoren der Module gehören in Home Assistant zum selben Gerät wie die Entladeleistung: *Ja*.

Du findest die Frage dann unter *Batterieplaner → Geräte → PV-Anlage → Erweiterte Einstellungen*. Sonst steht sie
direkt bei der PV-Anlage, und unter *Batterieplaner → Diagnose* erscheint ein Hinweis, bis du *Ja* oder *Nein* gewählt
hast.

**Mehrere PV-Anlagen:** Hast du zum Beispiel Module an der Powerstation und dazu welche auf dem Dach, lege sie einzeln
an und beantworte die Frage für jede. Der Planer lässt beim Halten dann nur den Solarstrom der Anlagen mit *Ja* durch.
Stehen die Sensoren beider Anlagen bisher in einer gemeinsamen PV-Anlage, entferne dort die Sensoren der Dachmodule.
Lege dann unter *Batterieplaner → Geräte* eine [zweite PV-Anlage](setup.md#später-ändern) an und trage sie dort ein.

**Ausprobieren, wenn du unsicher bist:** Das lohnt sich nur bei Modulen, die am selben Gerät hängen wie die Batterie.
Bei eigenem Wechselrichter ist es immer *Nein*. Warte, bis die Sonne scheint, und gehe so vor:

1. Stelle in der *Übersicht* des Batterieplaners den Modus auf *Nur empfehlen*. Dann verstellt er nichts.
2. Sieh unter *Batterieplaner → Geräte → Wechselrichter* nach, was bei *Entladeleistung* und bei
   *Wechselrichter-Ausgangsleistung* eingetragen ist. Suche beides unter *Einstellungen → Geräte & Dienste →
   Entitäten*.
3. Stelle die Entladeleistung dort auf 0 W und warte ein paar Minuten.
4. Sinkt die Wechselrichter-Ausgangsleistung fast auf 0 W, wähle *Ja*. Zeigt sie weiter den Solarstrom, wähle *Nein*.
5. Stelle den Modus wieder auf *Automatisch*.

## Netzbezug begrenzen

Laden Auto und Batterie gleichzeitig, kann das den Hausanschluss überlasten, im schlimmsten Fall löst eine Sicherung
aus. Dafür kannst du eine Grenze eintragen, zum Beispiel 7 kW. Zieht dein Haus mehr aus dem Netz, lädt der Planer die
Batterie langsamer aus dem Netz oder macht eine Pause. Solarstrom lädt sie weiter. Ohne Ladestation fürs Auto
(Wallbox) oder andere große Verbraucher brauchst du die Grenze meist nicht.

**Wichtig: Die Grenze ersetzt nicht die Sicherungen im Haus.** Gebremst wird nur die Batterie, nicht das Auto oder
andere Geräte. Verbrauchen sie allein schon mehr, wird die Grenze trotzdem überschritten. Außerdem reagiert der Planer
erst, wenn dein Stromzähler einen neuen Wert meldet. Welcher Wert für deinen Anschluss passt, sagt dir ein Elektriker.

So geht es: Öffne links in der Seitenleiste *Batterieplaner → Geräte → Stromzähler → Erweiterte Einstellungen*, dann
bei **Höchster Netzbezug (ganzes Haus)** den Wert in kW eintragen und speichern. Danach steht unter *Batterieplaner →
Diagnose* ein Hinweis, der mit „Netzbezug begrenzt“ beginnt. Willst du die Grenze wieder loswerden, leere das Feld.

Was dann passiert:

- **Beim Planen:** Der Planer lädt in jeder Viertelstunde nur so viel, wie neben dem erwarteten Verbrauch noch Platz
  hat. Den Rest lädt er in anderen günstigen Stunden. Gibt es davon zu wenige, wird die Batterie nicht ganz so voll.
- **Beim Laden:** Mit jedem neuen Wert des Stromzählers prüft er, wie viel noch frei ist. Er bleibt etwa 100 W unter
  deiner Grenze. Wird es zu viel, lädt die Batterie sofort langsamer. Wieder schneller lädt sie erst, wenn etwa eine
  Minute lang genug frei war.
- **Reicht der Platz gar nicht mehr**, macht das Laden Pause. Weiter geht es, wenn fünf Minuten lang genug frei war.
  So schaltet nichts ständig hin und her. Lässt sich deine Ladeleistung nicht einstellen, zum Beispiel bei einer
  Steckdose, die nur an und aus kann, gibt es nur volles Laden oder Pause.
- **Liefert der Stromzähler länger als zwei Minuten keinen Wert**, macht das Laden Pause, bis er wieder da ist.

Unter *Diagnose* steht, ob die Grenze das Laden gerade bremst und wie viel Leistung noch frei ist.

### Grenze je Phase

In vielen Häusern kommt der Strom über drei Leitungen an, die Phasen L1, L2 und L3. Jede versorgt einen Teil der
Geräte. Hängen Auto und Batterie an derselben Phase, kann diese überlastet sein, obwohl das ganze Haus noch unter
seiner Grenze liegt. Dafür gibt es drei weitere Felder an derselben Stelle. Du brauchst sie nur, wenn dein Stromzähler
in Home Assistant für jede Phase einen eigenen Wert liefert:

| Feld | Was du einträgst |
|---|---|
| Netzleistung je Phase (L1, L2, L3) | die drei Sensoren, die zeigen, wie viel gerade über jede Phase aus dem Netz kommt, in dieser Reihenfolge |
| Höchster Netzbezug je Phase | die Grenze in kW, sie gilt für jede der drei Phasen |
| Phase der Batterie | an welcher Phase die Batterie lädt. Weißt du es nicht, lass *Weiß ich nicht* stehen, dann zählt immer die Phase, über die gerade am meisten Strom fließt. *Alle drei gleichmäßig* passt nur, wenn deine Batterie fest an drei Phasen angeschlossen ist, nicht bei einer normalen Steckdose |

Die Grenze für das ganze Haus und die Grenze je Phase gelten gleichzeitig. Du kannst auch nur eine von beiden nutzen.

### Freie Leistung für das Auto

Hast du wie oben beschrieben eine Grenze eingetragen, zeigt der Sensor **Freie Leistung für das Auto**, wie viel Watt das Auto gerade
zusätzlich aus dem Netz laden darf, ohne dass die Grenze überschritten wird. Beispiel: Die Grenze ist 7 kW, dein Haus
zieht gerade 5 kW. Dann zeigt der Sensor 2.000 W. Nutze besser nicht alles davon, ein kleiner Abstand schadet nie. Ist
die Zahl negativ, zieht dein Haus schon zu viel, und das Auto sollte langsamer laden. Mit einer Grenze je Phase gibt es den Sensor
zusätzlich für L1, L2 und L3. Du findest ihn unter *Einstellungen → Geräte & Dienste → Smart Battery Planner*.

- **Das Auto hat Vorrang:** Lädt die Batterie gerade aus dem Netz, zählt ihre Ladeleistung als frei. Nimmt das Auto sie
  sich, lädt die Batterie von selbst langsamer.
- **Die Batterie hat Vorrang:** Soll das Auto warten, bis die Batterie fertig ist, nimm stattdessen den Wert *Wenn die
  Batterie Vorrang hat*. Du siehst ihn, wenn du den Sensor anklickst.

Der Planer steuert das Auto nicht selbst. Der Sensor ist für deine eigene Automation oder für das Programm deiner Wallbox
gedacht. Ein Beispiel zum Kopieren steht unter
[Auto mit der freien Leistung laden](entities.md#auto-mit-der-freien-leistung-laden).

## Nur Empfehlungen, eigene Automationen

Bei der Einrichtung *Nur Empfehlungen, keine Steuerung* wählen und die Felder zum Steuern leer lassen, dann Modus
**„Nur empfehlen“** wählen und die Sensoren **„Aus Netz laden“** und **„Entladen erlaubt“** (beide kennen nur „an“ und
„aus“) in eigenen Automationen verwenden. Beispiel: Eine Automation schaltet die Steckdose vor dem Ladegerät ein,
solange „Aus Netz laden“ an ist. Sie steht fertig unter [Steckdose vor dem Ladegerät
schalten](entities.md#steckdose-vor-dem-ladegerät-schalten).

## Cloud-Batterien

Manche Geräte sprechen nur über das Internet mit Home Assistant, über die *Cloud* des Herstellers. Powerstations wie die
EcoFlow Delta oder River mit Mikro-Wechselrichter (z. B. PowerStream) gehören dazu,
melden sich mal verspätet und schalten sich bei leerem Akku ganz ab. Die Integration bringt dafür einiges mit –
nützlich für alle Batterien, die über eine Cloud angebunden sind:

- **Ladestand trotz Verbindungsabbruch:** Ein zweiter Ladestand-Sensor (z. B. der des Mikro-Wechselrichters)
  springt ein; fehlt jeder Wert, rechnet die Integration den Ladestand aus den Messungen der smarten Steckdosen
  weiter. Alte, stehen gebliebene Werte erkennt sie.
- **Planung ohne jeden Ladestand:** Nach einem Neustart mit leerer, abgeschalteter Batterie plant die Integration,
  als wäre sie leer – und lädt, sobald es sich lohnt.
- **Leere Batterie wieder aufwecken:** Mit *Batterieplaner → Geräte → Batterie → Erweiterte Einstellungen → Batterie
  bei Verbindungsverlust aufwecken* schaltet die Integration kurz das Netzladen ein, wenn kein Ladestand mehr kommt –
  eine eigene Automation dafür brauchst du nicht.
- **Nulleinspeisung über den Mikro-Wechselrichter:** Die Abgabe ins Haus folgt dem Stromzähler. Beim *Halten* geht
  der Sonnenstrom weiter ins Haus, die gespeicherte Energie bleibt für später – auch wenn der Regler nur grobe
  Schritte anbietet.
- **Betriebsmodus umschalten:** Eine Modus-Auswahl wie „Vorrang Speichern“ / „Vorrang Versorgen“ stellt die
  Integration je nach Plan um.
- **Netzladen über eine smarte Steckdose** vor dem AC-Eingang – schnell und unabhängig von der Cloud; ihre Messung
  zeigt genau, wie viel aus dem Netz geladen wurde.
- **Rücksicht auf die Cloud:** Geschaltet wird nur bei Änderungen und mit einstellbarem Mindestabstand.

> **Tipp:** Trage denselben minimalen Ladestand in der Integration und in der App des Herstellers ein, dann rechnet
> die Planung mit der Energie, die wirklich nutzbar ist. **Ausnahme:** Manche Batterien (z. B. EcoFlow Delta)
> verbinden sich erst wieder, wenn sie ganz ausgegangen sind und neu starten. Nur bei ihnen trägst du an beiden
> Stellen 0 % ein und schaltest *Batterie bei Verbindungsverlust aufwecken* ein – siehe
> [FAQ](../../FAQ.md#meine-batterie-verliert-regelmäßig-die-verbindung).

## Dein Gerät ergänzen

Dein Gerät läuft gut mit dem Batterieplaner? Dann hilf anderen mit deinen Einstellungen:

1. Kopiere die Vorlage unten und trage ein, welche Entität in welches Feld gehört.
2. Schick sie als Pull Request für diese Seite oder poste sie im
   [Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372).

```markdown
## Hersteller und Modell

Integration in Home Assistant: `name_der_integration`

| Feld | Entität |
|---|---|
| Batterie-Ladestand | |
| Schalter Netzladen / Ladeleistung Netzladen | |
| Entladeleistung | |
| Modus-Auswahl | |
| Netzleistung | |
| Wechselrichter-Ausgangsleistung | |

Modus-Optionen: Aus Netz laden → … · Halten → … · Entladen → …

Besonderheiten: …
```
