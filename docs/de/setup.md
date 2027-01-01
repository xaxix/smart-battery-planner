# Einrichtung

[English](../en/setup.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Beim Hinzufügen der Integration führt dich ein Assistent durch vier kurze Schritte. Begriffe, die du nicht kennst, stehen
[unten erklärt](#begriffe). Installation und Kurzfassung stehen auf der
[Startseite](../../README.de.md#installation-und-einrichtung).

**Inhalt:** [Die Schritte](#die-schritte) · [Was gehört wohin?](#was-gehört-wohin) · [Hinweise zu einzelnen
Feldern](#hinweise-zu-einzelnen-feldern) · [Später ändern](#später-ändern) · [Alle Felder](#alle-felder) ·
[Anwesenheit und Urlaub](#anwesenheit-und-urlaub) · [Entfernen](#entfernen) · [Begriffe](#begriffe)

## Die Schritte

### Deine Anlage

Der Assistent stellt zuerst eine einzige Frage: **Wie ist die Batterie angeschlossen?** Danach richten sich die
Voreinstellungen.

Ein *Wechselrichter* ist das Gerät, das den Strom aus Solarmodulen oder Batterie für die
Steckdosen im Haus umwandelt.

| Antwort | Passt, wenn … | Beispiel |
|---|---|---|
| *Powerstation oder Akku mit Mikro-Wechselrichter (Balkonkraftwerk)* | Batterie und Wechselrichter zwei Geräte sind und beide an normalen Steckdosen hängen | EcoFlow Delta mit PowerStream |
| *Hybrid-Wechselrichter mit Batterie* | Solarmodule und Batterie am selben, fest eingebauten Wechselrichter hängen | Sungrow, Huawei, Fronius |
| *Batterie mit eigenem Wechselrichter am Hausnetz* | die Batterie über ein einziges Kabel lädt und abgibt, auch wenn Solarmodule direkt in ihr stecken | Balkonspeicher mit nur einem Stecker |
| *Nur Empfehlungen, keine Steuerung* | der Planer nichts schalten soll | |
| *Anders / weiß nicht* | du unsicher bist; du füllst die Felder dann selbst aus | |

Danach sucht die Integration passende *Entitäten* – so nennt Home Assistant einzelne Messwerte und Schalter – und füllt
die Felder vor. Du prüfst die Vorschläge und ergänzt, was fehlt. Jedes Feld zeigt die erwartete Einheit und ein Beispiel.
Was du selten brauchst, liegt im eingeklappten Abschnitt **„Erweiterte Einstellungen“** und startet mit sinnvollen Werten.

**Schlägt er die falschen Sensoren vor?** Dann gibst du in diesem ersten Schritt unter „Erweiterte Einstellungen“ an, wo
er suchen soll. Alle Angaben dort sind freiwillig:

| Feld | Wofür |
|---|---|
| **Integration der Batterie / des Wechselrichters / des Stromzählers** | Vorschläge kommen nur von diesen Geräten |
| **Mess-Steckdose vor der Batterie** – die Steckdose, in der das Ladekabel der Batterie steckt | schaltet das Laden und misst, wie viel aus dem Netz geladen wird |
| **Mess-Steckdose am Wechselrichter** – die Steckdose, über die der Strom ins Haus kommt | misst, wie viel Strom Solarmodule und Batterie ans Haus abgeben |

**Nur ein Stecker?** Lädt und liefert deine Batterie über dasselbe Kabel, lass beide Felder für die Mess-Steckdosen
leer. Wäre die Steckdose als Ladeschalter eingetragen, könnte die ausgeschaltete Batterie auch das Haus nicht mehr
versorgen. Nimm stattdessen die Messwerte und Schalter der Batterie selbst.

### Batterie

Ladestand-Sensor, nutzbare Kapazität, maximale Lade- und Entladeleistung. Die *nutzbare* Kapazität ist die Energie,
die du wirklich entnehmen kannst. Steht im Datenblatt nur eine Zahl, nimm diese. Unter „Erweiterte Einstellungen“:
minimaler Ladestand (voreingestellt 10 %; diesen Rest behält die Batterie immer, du musst ihn nicht von der Kapazität
abziehen) und maximaler Ladestand, Wirkungsgrad, zweiter Ladestand-Sensor für Geräte mit Verbindungsabbrüchen. Meldet
sich deine Batterie nach einem Verbindungsabbruch erst wieder, wenn sie ganz leer war (z. B. EcoFlow Delta), stelle
den minimalen Ladestand auf 0 %.

### Strompreis

Bist du bei **Tibber**, wähle Tibber. Mehr ist nicht nötig, denn Tibber liefert fertige Endpreise.

Bei **anderen dynamischen Tarifen** nimmst du die Börsenpreise. Dafür richtest du zuerst die Integration Nord Pool
oder EPEX Spot ein. Bei Nord Pool wählst du *Nord Pool*, bei EPEX Spot und allen anderen *Sensor mit
Preisprognose-Attributen* und dann den Preis-Sensor. Er muss die Preise der nächsten Stunden kennen: Die Preisliste
siehst du, wenn du unter *Entwicklerwerkzeuge → Zustände* nach dem Sensor suchst. Trage dann unter „Erweiterte
Einstellungen“ ein, was dein Anbieter auf den Börsenpreis aufschlägt (Netzentgelte, Abgaben), **ohne Mehrwertsteuer**,
und darunter den Satz der Mehrwertsteuer. Beides steht im Vertrag oder auf der Rechnung; in Deutschland sind es meist
15 bis 20 ct/kWh und 19 %.

Bei **Einspeisevergütung** trägst du ein, was du für eine kWh Solarstrom bekommst, die du ins Netz abgibst. Bekommst du
nichts, lass 0 stehen. Ändert sich der Betrag im Laufe des Tages, siehe
[Wechselnde Einspeisevergütung](strategy.md#wechselnde-einspeisevergütung).

### Messung & Steuerung

Hier siehst du, was der Assistent gefunden hat. Prüfe es und ergänze, was du hast. Alles ist freiwillig.

**Zum Messen:**

- *Netzleistung* – was am Hauptzähler gerade fließt: Plus heißt, du beziehst Strom, Minus heißt, du speist ein.
- *Wechselrichter-Ausgangsleistung* – was der Wechselrichter gerade ans Haus abgibt. Bei einem Hybrid-Wechselrichter nur
  der Solarstrom, siehe [Hybrid-Wechselrichter](devices.md#hybrid-wechselrichter-mit-batterie).
- *PV-Erzeugung* – was deine Solarmodule gerade erzeugen. Hat jedes Modul einen eigenen Sensor, wähle alle aus; sie werden
  addiert.
- *PV-Prognose* – die Vorhersage für deinen Solarstrom. Sie kommt aus einer eigenen Integration, z. B.
  *Forecast.Solar*, die du unter *Einstellungen → Geräte & Dienste* hinzufügst. Hast du noch keine, lass das Feld leer
  und trage sie später nach. So lange plant der Planer ohne Sonne.
- *Batterie geladene / entladene Energie* (unter „Erweiterte Einstellungen“) – die Zähler der Batterie, nötig für die
  Ersparnis.
- *AC-Ladeleistung der Batterie* (unter „Erweiterte Einstellungen“) – wie viel Watt die Batterie gerade aus der Steckdose
  lädt. Mit diesem Wert und der Wechselrichter-Ausgangsleistung entsteht die [Bilanz](sidebar.md#bilanz).

**Zum Steuern:** Lass diese Felder leer, wenn der Planer nur empfehlen soll oder du erst einmal zusehen möchtest.
Nachtragen geht jederzeit. **Achtung:** Trägst du hier etwas ein, steuert der Planer die Batterie direkt nach dem
Abschluss. Soll er das, trägst du ein, was deine Batterie davon anbietet. Du brauchst nicht alles:

- *Schalter Netzladen* oder *Ladeleistung Netzladen* (unter „Erweiterte Einstellungen“) – damit die Batterie aus dem Netz
  lädt. Eins von beiden genügt.
- *Entladeleistung* – wie viel Strom die Batterie ans Haus abgibt. Schalte dann in der App des Herstellers die eigene
  Regelung (Nulleinspeisung, Verknüpfung mit einem Stromzähler) aus, sonst arbeiten beide gegeneinander.
- *Art der Entladeleistung* (unter „Erweiterte Einstellungen“) – hast du ein Messgerät am Hauptzähler, nimm *Stromzähler
  folgen (Nulleinspeisung)*: Die Batterie gibt dann nur so viel ab, wie das Haus gerade braucht. Ohne Messgerät bleibt
  *Feste Leistung*, voreingestellt sind 200 W.
- *Modus-Auswahl* – der Betriebsmodus deiner Batterie, z. B. „Eigenverbrauch“ oder „Zwangsladen“. Das ist etwas
  anderes als der *Modus* des Planers („Automatisch“, „Nur empfehlen“). Trägst du hier etwas ein, folgt ein kurzer
  Zusatzschritt: Du ordnest jeder Aktion die [passende Option](#modus-auswahl) zu.

Welche Entitäten bei verbreiteten Geräten passen, steht unter [Empfohlene Einstellungen](devices.md).

### Fertig – und jetzt?

Links in der Seitenleiste steht jetzt **Batterieplaner**. Siehst du dort Ladestand, Preis und einen Plan, hat alles
geklappt. Sonst sagt der Reiter *Diagnose*, was fehlt.

Der Modus steht am Anfang auf *Automatisch*: Hast du eine Steuerung eingetragen, schaltet der Planer die Batterie
sofort. Willst du erst zusehen, stelle in der Kachel *Modus* **Nur empfehlen** ein.

Die Regeln unter [Strategie](strategy.md) starten mit Standardwerten und lassen
sich später einstellen.

## Was gehört wohin?

Das Schaubild zeigt eine verbreitete Installation: Batterie und Wechselrichter hängen an Mess-Steckdosen, am
Hauptzähler misst ein Leistungsmesser. Jede Nummer steht für ein Gerät. Rechts steht, welche Werte es liefert, in
welches Feld sie gehören und in Blau, auf welcher Seite des Batterieplaners du das Feld nach der Einrichtung findest. Den
Batterieplaner öffnest du links in der Seitenleiste von Home Assistant. Bei der Einrichtung heißen die Felder genauso.
*Erweitert* heißt dabei: unter „Erweiterte Einstellungen“. Hast du nicht alle Geräte, trägst du einfach ein, was
vorhanden ist.

<p align="center"><img src="../../assets/setup.svg" alt="Typische Installation: 1 Hauptzähler liefert die Netzleistung; 2 Mess-Steckdose vor der Batterie liefert Schalter Netzladen, AC-Ladeleistung und aus dem Netz geladene Energie; 3 Mess-Steckdose am Wechselrichter liefert die Wechselrichter-Ausgangsleistung; 4 Batterie liefert Ladestand, Energiezähler und Ladeleistung; 5 Wechselrichter liefert PV-Erzeugung, Entladeleistung, Modus-Auswahl und zweiten Ladestand; 6 Stromtarif liefert die Preisquelle; 7 PV-Prognose" width="900"></p>

## Hinweise zu einzelnen Feldern

### Die richtige Entität finden

Eine *Entität* ist in Home Assistant ein einzelner Messwert oder Schalter, z. B. `sensor.batterie_ladestand`. Der Teil
vor dem Punkt sagt, was es ist: `sensor` ist ein Messwert, `switch` ein Schalter, `number` eine einstellbare Zahl und
`select` eine Auswahlliste.

**Leistung oder Energie?** *Leistung* in Watt (W) ist, was gerade fließt. *Energie* in Kilowattstunden (kWh) ist, was
sich über die Zeit angesammelt hat – wie Tempo und Kilometerstand im Auto.

Der Assistent schlägt passende Entitäten vor – am treffsichersten, wenn du im ersten Schritt **Deine Anlage** unter
„Erweiterte Einstellungen“ die Integrationen und Mess-Steckdosen angibst. Zum Prüfen: *Einstellungen → Geräte &
Dienste → Entitäten* öffnen und nach dem Gerät suchen. Die Einheit hilft bei der Zuordnung:

| Feld | Einheit | Woran du sie erkennst |
|---|---|---|
| Ladestand | % | Wert zwischen 0 und 100, steigt beim Laden |
| Netzleistung, Wechselrichter-Ausgangsleistung, PV-Erzeugung | W oder kW | ändert sich laufend |
| Energiezähler geladen / entladen | kWh oder Wh | steigt nur an, wird nie kleiner |
| Ladeleistung, Entladeleistung (Steuerung) | W | eine einstellbare Zahl (`number`) |
| Schalter Netzladen | – | `switch` mit an/aus |
| Modus-Auswahl | – | `select` mit mehreren Optionen |

### Kapazität und Leistung

- **Nutzbare Kapazität:** die Energie, die du der Batterie entnehmen kannst, laut Datenblatt (z. B. 2,0 kWh). Steht
  dort nur eine Zahl, nimm diese. Bei mehreren gekoppelten Akkus die Summe.
- **Max. Ladeleistung aus dem Netz:** mit welcher Leistung die Batterie aus der Steckdose lädt bzw. welche
  Ladeleistung du einstellst (z. B. 800 W).
- **Max. Entladeleistung:** wie viel die Batterie bzw. der Wechselrichter höchstens ins Haus abgibt (z. B. 800 W
  bei einem Balkonkraftwerk).

> **Tipp:** Lädt dein Akku kurz vor voll langsamer, trage einen etwas niedrigeren maximalen Ladestand ein (unter
> „Erweiterte Einstellungen“) – dann passt der Plan besser zur echten Ladekurve.

### Netzleistung

Die Netzleistung misst den **ganzen Haushalt am Hauptzähler**: positiv bei Bezug aus dem Netz, negativ bei
Einspeisung. Liefert dein Zähler Bezug und Einspeisung als zwei getrennte Sensoren, trägst du den Bezug bei
*Netzleistung* und die Einspeisung bei *Einspeiseleistung* ein (bei der Einrichtung unter „Erweiterte Einstellungen“).

**Stimmt das Vorzeichen?** Schalte den Wasserkocher ein: Der Wert muss steigen. Sinkt er, brauchst du einen Sensor mit
gedrehtem Vorzeichen: *Einstellungen → Geräte & Dienste → Helfer → Helfer erstellen → Template → Sensor*. Als Vorlage trägst
du `{{ -(states('sensor.dein_zaehler') | float) }}` mit dem Namen deines Sensors ein, als Einheit W, als Geräteklasse
*Leistung* und als Zustandsklasse *Messung*.

Aus diesem Sensor lernt die Integration deinen Verbrauch. Home Assistant merkt sich die Werte fast aller Zähler von
selbst, du musst dafür nichts tun.

### Mess-Steckdose vor der Batterie

Eine smarte Steckdose vor dem Ladeeingang der Batterie (z. B. Shelly Plug) ist sehr nützlich und liefert gleich
mehrere Werte (Nummer 2 im [Schaubild](#was-gehört-wohin)):

| Wert der Steckdose | Feld | Wo |
|---|---|---|
| Schalter | *Schalter Netzladen* | Geräte → Batterie |
| Leistung (W) | *AC-Ladeleistung der Batterie* | Geräte → Batterie |
| Energie (kWh) | *Aus dem Netz geladene Energie* | Geräte → Batterie → „Erweiterte Einstellungen“ |

Die Leistung sorgt dafür, dass Netzladen nicht als Hausverbrauch gelernt wird, und hilft beim Schätzen des
Ladestands. Mit dem Energiezähler teilt die Integration die Ersparnis genau in „günstiges Netzladen“ und „PV“ auf.

> **Tipp:** Zeigt die Steckdose nur die Leistung und keine Energie, lass das Feld für die Energie leer. Wer es genauer
> möchte, legt den Zähler selbst an: *Einstellungen → Geräte & Dienste → Helfer → Helfer erstellen → Integral* und
> dort die Leistung der Steckdose wählen.

Die Energiezähler *Batterie geladene / entladene Energie* kommen dagegen von der Batterie selbst: Sie zählen
alles, was hinein- und herausgeht – auch PV.

### Modus-Auswahl

Viele Batterien und Wechselrichter haben einen Betriebsmodus, z. B. „Eigenverbrauch“, „Zwangsladen“ oder „Backup“.
Trägst du diese Auswahl bei der Einrichtung ein, fragt der nächste Schritt, welche Option zu welcher Aktion gehört. Später
findest du beides unter *Batterieplaner → Geräte → Wechselrichter*, wenn dort *Betriebsmodus umschalten* gewählt ist:

| Aktion der Integration | Was passieren soll | typische Option |
|---|---|---|
| Aus Netz laden | Die Batterie lädt aus dem Netz. | Zwangsladen, Netzladen, „Prioritize power storage“ |
| Halten | Die Batterie gibt nichts ab und spart ihren Strom für später auf. | Standby, Backup, Speichern. Ist auch eine *Entladeleistung* eingetragen: dieselbe Option wie bei *Entladen* |
| Entladen | Die Batterie versorgt das Haus. | Eigenverbrauch, „Prioritize power supply“ |
| PV einspeisen | Solarstrom geht zuerst ins Netz, siehe [Sonnenstrom netzfreundlich speichern](strategy.md#netzdienliches-pv-laden). | leer lassen |

Mit einer *Entladeleistung* hält der Planer die Batterie, indem er die Leistung herunterregelt. Deshalb braucht *Halten* dann
keinen eigenen Betriebsmodus.

Die Integration stellt den Modus dann passend zur geplanten Aktion um. Nimm für *Halten* keine Option, die das Laden
aus dem Netz erzwingt. Gibt es keine passende, lass das Feld leer. Halten geht dann nur, wenn eine *Entladeleistung*
oder ein *Schalter Entladen* eingetragen ist; sonst versorgt die Batterie das Haus auch in diesen Stunden.

## Später ändern

Nach der Einrichtung legt der Planer aus deinen Angaben einzelne Geräte an: **Batterie**, **Wechselrichter**,
**PV-Anlage** und **Stromzähler**. In der Seitenleiste änderst du alles an zwei Stellen:

- **Batterieplaner → Geräte:** alles, was zu einem Gerät gehört. Klicke unter *Deine Anlage* auf das Gerät, ändere die
  Felder und drücke **Speichern**. Du siehst nur Felder, die zu deinem Gerät passen.
- **Batterieplaner → Einstellungen:** alles, was für das ganze Haus gilt, also *Hausverbrauch*, *Strompreis* und
  *Strategie*.

**Zweiter Wechselrichter oder zweite PV-Anlage?** Klicke unter *Batterieplaner → Geräte* auf *Batterie,
Wechselrichter, PV-Anlage oder Zähler hinzufügen* und wähle auf der Seite, die sich öffnet, *Wechselrichter
hinzufügen* oder *PV-Anlage hinzufügen*. Jede PV-Anlage bekommt ihre eigene Vorhersage, zum Beispiel Dach und Garage.
Beantworte dort auch die Frage, ob die Entladeleistung diesen Solarstrom begrenzt, siehe [Solarstrom beim
Halten](devices.md#solarstrom-beim-halten).
Gesteuert wird der Wechselrichter aus der Einrichtung, er steht in der Liste oben. Die anderen zählen beim
Hausverbrauch mit.

**Zweite Batterie?** Jeder Planer steuert genau eine Batterie. Füge den Smart Battery Planner dafür ein zweites Mal
hinzu, siehe [Mehrere Batterien](multiple-batteries.md).

**Vieles auf einmal geändert?** Klicke im Batterieplaner ganz unten in der *Übersicht* auf *Assistent öffnen*. Du
landest auf der Seite der Integration; dort auf *Konfigurieren* und **Anlage & Assistent**. Der Assistent stellt die
Frage zur Anlage erneut und sucht deine Sensoren und Schalter neu. Übernommen wird das erst, wenn du danach im Menü
**Speichern** wählst.

## Alle Felder

Bei der ersten Einrichtung stehen die Felder der Geräte zusammen im Schritt *Messung & Steuerung*. Danach findest du
sie hier. Die *max. Entladeleistung* aus dem Schritt *Batterie* steht dann beim Wechselrichter.

| Wo in der Seitenleiste | sichtbar | unter „Erweiterte Einstellungen“ |
|---|---|---|
| **Geräte → Batterie** | Wie wird die Batterie aus dem Netz geladen, Batterie-Ladestand, nutzbare Kapazität, max. Ladeleistung aus dem Netz, Schalter Netzladen, Ladeleistung Netzladen, AC-Ladeleistung der Batterie | minimaler und maximaler Ladestand, Gesamtwirkungsgrad, gemessenen Wirkungsgrad verwenden, zweiter Ladestand-Sensor, Ladestand bei Ausfällen schätzen, Batterie bei Verbindungsverlust aufwecken, Dauer des Weck-Impulses, Batterie geladene und entladene Energie, aus dem Netz geladene Energie |
| **Geräte → Wechselrichter** | Wie wird der Wechselrichter gesteuert, max. Entladeleistung (Obergrenze in Watt), Wechselrichter-Ausgangsleistung, Entladeleistung (der Regler, den der Planer verstellt), Modus-Auswahl mit den Optionen je Aktion | Batterieleistung (Hybrid-Wechselrichter), Batterieleistung negativ beim Entladen, Schalter Entladen, Art der Entladeleistung, feste Entladeleistung, Mindestabstand zwischen Änderungen |
| **Geräte → PV-Anlage** | PV-Erzeugung, PV-Prognose | [Begrenzt die Entladeleistung auch diesen Solarstrom?](devices.md#solarstrom-beim-halten), Faktor PV-Prognose, PV-Prognose automatisch anpassen, PV-Hinweis ab Abweichung pro Tag (ab wann Home Assistant eine schlechte Vorhersage meldet) |
| **Geräte → Stromzähler** | Netzleistung, Einspeiseleistung | höchster Netzbezug für das ganze Haus und je Phase, siehe [Netzbezug begrenzen](devices.md#netzbezug-begrenzen) |
| **Einstellungen → Hausverbrauch** | Anwesenheit | Grundlast, Anteil am Hausverbrauch, Lernzeitraum, Zustände für lange Abwesenheit, Mindestdauer der Abwesenheit, Rückkehr |
| **Einstellungen → Strompreis** | Preisquelle: Tibber, Nord Pool oder Sensor mit Preisprognose-Attributen; Einspeisevergütung als fester Betrag oder Sensor | Zusatzkosten und Mehrwertsteuer (für reine Börsenpreise) |
| **Einstellungen → Strategie** | Immer laden unter, Bei negativen Preisen voll laden, Voll laden, wenn günstig, Zuschlag auf den Verbrauch, Netzdienliches PV-Laden, Regelmäßig voll laden | Mindest-Preisvorteil |

**Dir fehlt ein Feld?** Die Fragen *Wie wird die Batterie aus dem Netz geladen?* und *Wie wird der Wechselrichter
gesteuert?* gibt es erst nach der Einrichtung. Der Planer hat sie aus deinen Angaben schon beantwortet. Beim
Wechselrichter hängt es von dieser Antwort ab, welche Felder du siehst: Die *Modus-Auswahl* erscheint nur bei
*Betriebsmodus umschalten*, und bei *Gar nicht* entfallen alle Felder zum Steuern. Lädt ein Hybrid-Wechselrichter
deine Batterie, fallen bei der Batterie die Felder für einen eigenen Ladeschalter weg.

## Anwesenheit und Urlaub

Im Urlaub braucht das Haus nur die Grundlast (Kühlschrank, Router, Standby). Damit die Batterie dann nicht für den
gewohnten Verbrauch aus dem Netz lädt, kann die Integration eine **lange Abwesenheit** berücksichtigen: Sie plant
dann mit der *Grundlast* statt mit dem gelernten Verbrauch und lässt diese Zeit beim Lernen weg – nach dem Urlaub
stimmt die Prognose sofort wieder. **Kurze Abwesenheiten** (Einkaufen, Arbeit) ändern nichts: In dieser Zeit läuft
oft die Waschmaschine.

Einrichten in der Seitenleiste unter *Batterieplaner → Einstellungen → Hausverbrauch*:

| Feld | Was eintragen |
|---|---|
| **Anwesenheit** | Eine Entität, die die Abwesenheit anzeigt – siehe unten. |
| **Zustände für lange Abwesenheit** *(Erweiterte Einstellungen)* | Bei einem Helfer mit eigenen Zuständen: der Zustand der langen Abwesenheit, z. B. `lange Abwesenheit` – zuerst die *Anwesenheit* auswählen und speichern, dann hier den Zustand wählen. Sobald der Helfer ihn hat, giltst du als abwesend, ohne Mindestdauer. |
| **Mindestdauer der Abwesenheit** *(Erweiterte Einstellungen)* | Ohne eigene Zustände: so lange muss niemand zu Hause sein, Standard 24 h. |
| **Rückkehr** *(Erweiterte Einstellungen, optional)* | Ein Datum/Uhrzeit-Helfer mit dem Zeitpunkt der Rückkehr (siehe unten). |

Geeignete Entitäten für **Anwesenheit**:

- **Ein Helfer „Präsenzstatus“** (Auswahl) mit Zuständen wie *Anwesend*, *kurze Abwesenheit*, *lange Abwesenheit*,
  den deine Automationen setzen – im Feld *Zustände für lange Abwesenheit* wählst du dann `lange Abwesenheit` aus.
- **Eine Personengruppe** oder einzelne **Person**: abwesend, wenn niemand zu Hause ist – zusammen mit der
  *Mindestdauer*.
- **Die Zone Home** (`zone.home`): abwesend, wenn 0 Personen zu Hause sind.
- **Ein Schalter „Urlaub“** (`input_boolean`): abwesend, solange er an ist. Auch hier zählt die *Mindestdauer*; soll der
  Schalter schneller gelten, stelle sie kürzer ein.
- **Ein Präsenzmelder** (`binary_sensor` mit Geräteklasse *Anwesenheit* oder *Belegung*): abwesend bei „aus“.

Während einer langen Abwesenheit steht unter *Batterieplaner → Diagnose*, bis wann mit der Grundlast geplant wird. Die
Kachel *Aktion* unter *Batterieplaner → Übersicht* und die Karte *Energiefluss* zeigen „lange Abwesenheit“.

Willst du später nachsehen, von wann bis wann der Planer umgestellt hatte, öffne *Einstellungen → Geräte & Dienste →
Smart Battery Planner* und klicke bei den Entitäten auf **Lange Abwesenheit**. Den Sensor gibt es, sobald eine
*Anwesenheit* eingestellt ist. Er geht an, wenn der Planer umstellt: bei eigenen Zuständen sofort, sonst erst nach der
*Mindestdauer*. Du kannst dir auch eine Nachricht aufs Handy schicken lassen, wenn er angeht: Nimm ihn dafür als
Auslöser in einer Automation (*Einstellungen → Automationen & Szenen*).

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
| **PV** | Photovoltaik: Strom aus Solarmodulen. |
| **PV-Prognose** | Vorhersage, wie viel Strom deine Solarmodule in den nächsten Stunden erzeugen. |
| **Wechselrichter** | Gerät, das den Strom aus Solarmodulen oder Batterie für die Steckdosen im Haus umwandelt. Ein *Mikro-Wechselrichter* ist ein kleiner für wenige Module, an einem *Hybrid-Wechselrichter* hängen Module und Batterie gemeinsam. |
| **Ladestand (SoC)** | Wie voll die Batterie ist, in Prozent. |
| **Halten** | Die Batterie gibt nichts von ihrem gespeicherten Strom ab und lädt nicht aus dem Netz. Was du dann noch als Abgabe siehst, ist Solarstrom, der direkt ins Haus geht. Ihr Strom bleibt für teurere Stunden, Solarstrom lädt sie weiter. |
| **Entität** | Ein einzelner Messwert oder Schalter in Home Assistant. |
| **Attribut** | Zusatzangabe zu einem Sensor. Du siehst sie unter *Entwicklerwerkzeuge → Zustände*. |
| **AC-Ladeleistung** | Leistung, mit der die Batterie aus der Steckdose lädt (AC = Wechselstrom, also der Strom aus der Steckdose). |
| **Grundlast** | Strom, den das Haus immer braucht, z. B. für Kühlschrank und Router. |
| **Mindest-Preisvorteil** | So viel musst du je kWh mindestens sparen, damit sich das Laden lohnt. Der Betrag steht für die Abnutzung der Batterie. |
| **Blueprint** | Fertige Vorlage für eine Automation. Du füllst nur noch ein paar Felder aus. |
| **Nutzbare Kapazität** | Energie, die du der Batterie tatsächlich entnehmen kannst, in kWh. |
| **Netzladen** | Laden der Batterie mit Strom aus dem Netz (statt aus PV). |
| **Wirkungsgrad** | Anteil der geladenen Energie, der beim Entladen wieder herauskommt (z. B. 85 %). Der Rest geht beim Laden, Speichern und Umwandeln verloren. |
| **Nulleinspeisung** | Die Batterie gibt nur so viel ab, wie das Haus gerade braucht, damit kein Batteriestrom ins Netz geht. Gemessen wird am Stromzähler. |
| **Dynamischer Tarif** | Stromtarif, dessen Preis sich stündlich oder viertelstündlich ändert (z. B. Tibber). |
| **Instanz** | Einmal hinzugefügter Smart Battery Planner. Hast du mehrere Batterien, fügst du ihn für jede einmal hinzu. |
| **Lade-Schwellenpreis** | Bis zu diesem Preis lohnt es sich gerade, eine weitere kWh zu laden. |
