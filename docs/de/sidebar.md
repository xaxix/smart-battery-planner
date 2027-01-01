# Seitenleiste „Batterieplaner“

[English](../en/sidebar.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Nach der Einrichtung erscheint in der Seitenleiste von Home Assistant der Eintrag **Batterieplaner** (für
Administratoren). Hast du mehrere Batterien eingerichtet, wählst du sie oben rechts aus.

**Inhalt:** [Übersicht](#übersicht) · [Verlauf & Plan](#verlauf--plan) · [Bilanz](#bilanz) · [Geräte](#geräte) ·
[Einstellungen](#einstellungen) · [Diagnose](#diagnose)

## Übersicht

Kacheln zeigen auf einen Blick:

- **Aktion:** was die Batterie gerade tun soll. **Modus:** was der Planer darf. Den Modus schaltest du hier um; was
  jeder bedeutet, steht unter [Modi](entities.md#modi).
- **Ladestand:** wie voll die Batterie ist und woher der Wert kommt.
- **Preis jetzt** und **Kosten gespeicherte Energie:** was eine kWh aus dem Netz und was eine kWh aus der Batterie
  gerade kostet. Ist die Batterie günstiger, spart Entladen Geld.
- **Ersparnis heute** und **gesamt**.
- **Gemessener Wirkungsgrad:** wie viel vom geladenen Strom wieder herauskommt.
- **PV-Prognose:** wie gut die Vorhersage für deinen Solarstrom zuletzt gepasst hat. Beide Werte brauchen ein paar
  Tage; bis dahin siehst du, wie weit die Messung ist.

Darunter steht die [Karte Batterieplan](cards.md#karte-batterieplan). Die schraffierten Flächen zeigen, wann die
Batterie heute geladen oder entladen hat und wann Solarstrom ins Netz ging.

<p align="center"><img src="../../assets/panel-preview.png" alt="Übersicht in der Seitenleiste: Kacheln mit Aktion, Modus, Ladestand, Preis, Kosten der gespeicherten Energie, Ersparnis, Wirkungsgrad und PV-Prognose, darunter das Diagramm" width="720"></p>

## Verlauf & Plan

Eine Tabelle zeigt, was die Batterie wann gemacht hat und was sie als Nächstes vorhat. Jede Zeile ist ein
Abschnitt mit gleicher Aktion: Beginn, Ende, Ladestand, geladene und entladene Energie, durchschnittlicher
Strompreis und Ersparnis.

- **Vergangenes** stammt aus dem Verlauf von Home Assistant (Standard: 10 Tage).
- **Geplantes** steht unter der Linie *Jetzt*, mit dem **Grund** – z. B. „Günstig laden für die teuren Stunden ab
  18:00“.
- **Verlust beim Halten:** Beim Halten gibt die Batterie nichts ab und spart ihren Strom für später auf. Batterie und
  Wechselrichter verbrauchen dabei selbst ein paar Watt. Unter den Zeilen mit *Halten* steht, wie viel das ungefähr
  kostet oder gekostet hat: in kWh, in Prozent einer vollen Batterie und in Geld. Bei leerer Batterie oder weniger als
  0,01 kWh steht dort nichts. Der Planer rechnet diesen Verlust in seine Entscheidungen ein, du musst nichts tun.
  Der Wert ist geschätzt, auch im Rückblick: gemessener Eigenverbrauch mal Dauer. Der Ladestand in derselben Zeile
  kann deshalb etwas mehr oder weniger gefallen sein. Fehlt die Angabe überall, misst der Planer noch, wie viel
  Batterie und Wechselrichter selbst verbrauchen. Das läuft von selbst und dauert meist einige Tage. Unter
  [Diagnose](#diagnose) siehst du, wie weit die Messung ist.
- **Haushaltsgeräte** haben eigene Zeilen mit Startzeit, Programm und Verbrauch, ebenso laufendes und geplantes
  Laden des Autos. Startet ein Gerät erst nach Mitternacht, wähle *Nächste 2 Tage*.
- **Filtern** kannst du nach Zeitraum, *Vergangenheit* / *Planung* und Aktion, **sortieren** per Klick auf jede
  Spalte.
- **Ladeleistung:** Die Spalte zeigt die mittlere Leistung beim Netzladen. So fällt sofort auf, wenn die Batterie
  langsamer lädt als eingestellt. Mit *Ladeleistung zeigen* blendest du sie aus.

<p align="center"><img src="../../assets/panel-history.png" alt="Verlauf und Plan: Tabelle mit vergangenen Zeilen, darunter nach der Linie Jetzt die geplanten Zeilen mit Begründung; darüber Filter für Zeitraum, Vergangenheit, Planung und Aktionen" width="720"></p>

> **Tipp:** Mit *Nur mit Energiefluss* und einem Klick auf *Aus PV geladen* siehst du sofort, wann die Sonne am
> meisten in die Batterie gebracht hat. Wer mehr als 10 Tage sehen möchte und sich mit der Datei
> `configuration.yaml` auskennt, erhöht dort `recorder: purge_keep_days`.

## Bilanz

Die Bilanz zeigt, wie viel die Planung wirklich bringt. Der Kasten *Was bringt die Batterie?* zeigt, wie viel Geld du
gespart hast. Klicke ihn an, um ihn aufzuklappen. Dann siehst du auch den Verlust beim Halten (die Batterie
gibt nichts ab, verbraucht aber selbst etwas Strom) und deine Stromkosten in
sechs Varianten:

- **Ohne Batterie:** Das Haus nimmt allen Strom direkt aus Netz und PV.
- **Batterie ohne Planung:** Sie speichert nur überschüssigen Sonnenstrom und versorgt das Haus, sobald sie kann.
  So arbeiten die meisten Batterien ab Werk.
- **Einfache Zeitschaltung:** eine einfache Automation, wie man sie selbst bauen würde. Sie lädt jeden Tag in den rund
  zweieinhalb billigsten Stunden (10 % des Tages) und gibt in den rund sieben billigsten Stunden (30 %) nichts ab. Zum
  fairen Vergleich kennt sie den Sonnenstrom der nächsten 24 Stunden genau.
- **Jede Nacht auf 70 % geladen** und **jede Nacht auf 100 % geladen:** Die Batterie lädt jede Nacht zwischen 22 und 6 Uhr
  in den billigsten Stunden bis zu diesem Ladestand, höchstens bis zu deinem maximalen Ladestand. Bis 6 Uhr behält sie
  ihn, danach versorgt sie das Haus. Ob Sonne vorhergesagt ist, spielt dabei keine Rolle.
- **Mit Planung:** was tatsächlich passiert ist, gemessen am Stromzähler.

Über den Balken steht in Worten, wie die Planung im Vergleich abschneidet, auch dann, wenn eine einfachere Variante
günstiger gewesen wäre. Von den beiden Varianten mit festem Ladestand wird dort die günstigere genannt.

Der Unterschied zur Batterie ohne Planung ist der **Vorteil der Planung**. Im Winter kommt er fast nur vom
günstigen Laden aus dem Netz, im Sommer auch davon, dass Sonnenstrom für die
teuren Abendstunden in der Batterie bleibt.

<p align="center"><img src="../../assets/panel-balance.png" alt="Bilanz: Stromkosten ohne Batterie, mit Batterie ohne Planung, mit einfacher Zeitschaltung, jede Nacht auf 70 % oder 100 % geladen und mit Planung als Balken, darunter die Tabelle je Monat" width="720"></p>

### Was wird verglichen?

- **Nachgerechnet:** Alle Varianten außer *Mit Planung* hat es nie gegeben. Der Planer berechnet sie aus deinem gemessenen
  Verbrauch, der PV-Erzeugung und denselben Preisen. Dafür braucht die Integration die
  *Wechselrichter-Ausgangsleistung* und die *AC-Ladeleistung der Batterie*, bei einem Hybrid-Wechselrichter
  stattdessen die *Batterieleistung*.
- **Verschleiß:** Jede kWh, die eine Batterie abgibt, kostet in allen Varianten mit Batterie den *Mindest-Preisvorteil*. Er steht
  für die Abnutzung. So hat eine Variante, die viel öfter lädt und entlädt, keinen falschen Vorteil. Die Beträge
  liegen deshalb etwas über dem, was du für den Strom bezahlst.
- **Ausgelassene Stunden:** Stand ein Messwert eine Stunde oder länger still oder war die Batterie nicht
  erreichbar, bleibt diese Zeit außen vor. Unter dem Ergebnis steht, wie viele Stunden verglichen wurden.

### Was hätten die Empfehlungen gebracht?

Im Modus *Nur empfehlen* steuert der Planer deine Batterie nicht. *Mit Planung* zeigt dann nur, was ohne sein Zutun
passiert ist, und diese Stunden zählen im Kasten oben mit. Deshalb gibt es für diese Zeit einen eigenen Kasten. Er zeigt, was der Strom gekostet hat und was er
ungefähr gekostet hätte, wenn die Batterie den Empfehlungen gefolgt wäre. So siehst du, ob es sich lohnt, dem Planer die
Steuerung zu überlassen.

Der Planer schreibt jede Empfehlung in dem Moment auf, in dem er sie gibt. Im Nachhinein wird nichts verbessert. Für
Zeiten vor Version 2.2 gibt es keine aufgeschriebenen Empfehlungen, der Kasten beginnt also bei null. Ganz genau ist
der Wert nicht: Wäre die Batterie den Empfehlungen gefolgt, wäre sie manchmal voller oder leerer gewesen, und der Planer
hätte danach vielleicht etwas anderes empfohlen.

### Die Tabelle je Monat

Sie zeigt, wie viel aus dem Netz und aus PV geladen, entladen und ins Netz eingespeist wurde und wie viel die
Batterie gespart hat. Die Werte reichen bis zur Einrichtung der Integration zurück. Die Ersparnis ist dieselbe wie
auf den Kacheln. Vom Vergleich oben kann sie abweichen, vor allem, wenn dort viele Stunden fehlen.

Die Spalte **Verlust beim Halten** schätzt, wie viel Strom Batterie und Wechselrichter selbst verbraucht haben, während
die Batterie hielt: in kWh, in Prozent einer vollen Batterie und in Geld. Beispiel: 50 % heißt, dass im ganzen Monat
zusammen eine halbe Batterieladung verloren ging. Du musst das nicht von der Ersparnis abziehen, dort ist es schon
abgezogen. Solange noch nicht gemessen ist, wie viel Batterie und Wechselrichter selbst verbrauchen, fehlt die Spalte.
Die Messung läuft von selbst. Sie braucht mindestens 12 Stunden, in denen die Batterie weder lädt noch Strom abgibt und
keine Sonne scheint, meist also einige Tage. Unter [Diagnose](#diagnose) siehst du, wie weit sie ist.

**Mehrere Jahre:** Alle Monate seit der Einrichtung bleiben erhalten. Sobald es mehr als ein Jahr gibt, hat jedes Jahr
eine eigene Zeile mit seiner Summe. Beim neuesten Jahr siehst du die Monate sofort, frühere Jahre sind zugeklappt.
Klicke auf die Jahreszahl, um die Monate zu zeigen oder auszublenden. Ganz unten steht die Summe aller Jahre.

**Einstellungen geändert?** Hast du zum Beispiel eine größere Batterie eingetragen, rechnet der Batterieplaner nur das
laufende Jahr neu, und zwar alle Monate seit Januar. Vergangene Jahre bleiben, wie sie sind. Mit dem Knopf **„Bilanz neu
berechnen“** rechnest du alles neu, auch vergangene Jahre. Sie werden dann so gerechnet, als hättest du schon immer die
jetzigen Einstellungen gehabt. Das lässt sich nicht rückgängig machen.

## Geräte

Alles, was am Planer beteiligt ist, in drei Gruppen. Rechts siehst du sofort, was los ist, zum Beispiel „startet 21:30“
oder die aktuelle Leistung. Klicke ein Gerät an, um mehr zu sehen oder es zu ändern.

- **[Haushaltsgeräte](appliances.md#haushaltsgeräte):** Status, laufender oder geplanter Start, erwarteter Verbrauch und
  Dauer des nächsten Laufs und die gelernten Werte je Programm. Über fertige Vorlagen (*Blueprints*) starten sie zur
  günstigsten Zeit.
- **Deine Anlage:** Batterie, Wechselrichter, PV-Anlage und Stromzähler mit ihren [Feldern](setup.md#alle-felder). Du
  siehst nur, was zu deinem Gerät passt, und speicherst jedes Gerät einzeln.
- **[Großverbraucher](appliances.md#großverbraucher):** Wärmepumpe und Wallbox mit Leistung und erwartetem Verbrauch der
  nächsten 24 Stunden.

<p align="center"><img src="../../assets/panel-appliances.png" alt="Geräte: oben Geschirrspüler, Waschmaschine und Trockner mit Startzeit oder Status, darunter Links zu den Blueprints, dann Batterie, Wechselrichter, PV-Anlage und Stromzähler mit aktuellen Werten, unten Wärmepumpe und Wallbox" width="720"></p>

## Einstellungen

Was für das ganze Haus gilt: *Hausverbrauch*, *Strompreis* und *Strategie* (jede Regel als eigener einklappbarer Block).
Batterie, Wechselrichter, PV-Anlage und Stromzähler änderst du unter [Geräte](#geräte). Jeder Bereich wird einzeln
gespeichert; der Planer lädt danach mit den neuen Einstellungen.

**Anlage geändert?** Hast du ein Gerät getauscht, eine Mess-Steckdose ergänzt oder eine Integration neu eingerichtet,
lässt du die Felder vom Assistenten neu vorbelegen: Ganz unten in der *Übersicht* auf *Assistent öffnen* klicken, dann
*Konfigurieren → Anlage & Assistent*. Er sucht deine Messwerte und Schalter neu; gibst du unter „Erweiterte
Einstellungen“ Geräte an, nur bei diesen. Geändert wird erst etwas, wenn du im Menü **Speichern** wählst.

## Diagnose

Ganz oben steht die **Version**, die gerade läuft. Sie steht auch im [Kurzbericht](#kurzbericht-fürs-forum). Zeigt dein Browser
oder die App nach einem Update noch Teile der alten Version, zum Beispiel alte Karten auf dem Dashboard, erscheint
darunter ein Hinweis. Drücke dann **Seite neu laden**. Bleibt der Hinweis stehen, schließe die App oder den Browser
ganz und öffne sie wieder.

Die Diagnose beantwortet **„Warum lädt die Batterie heute Nacht nicht?“** mit den Zahlen des aktuellen Plans: günstigster
Preis, was eine kWh aus der Batterie dann kostet und wie viel in den teuren Stunden gebraucht wird. Außerdem prüft
sie die Einrichtung, jeweils mit einem Hinweis, was du ändern kannst:

- Liefern alle Sensoren Werte, und reicht ihr Verlauf für das Lernen? Nach einem Neustart von Home Assistant dauert es
  bei manchen Geräten bis zu einer Stunde, bis alle Werte da sind. So lange steht dort nur ein Hinweis, dass der Wert
  noch kommt. Fehlt er danach immer noch, erscheint eine Warnung.
- Kann der gelernte Verbrauch stimmen?
- Passen die Leistungssensoren eines Hybrid-Wechselrichters zusammen?
- Wie viel Strom verbrauchen Batterie und Wechselrichter selbst, und was kostet das, wenn die Batterie einen ganzen Tag
  hält?
- Wie stehen Wirkungsgrad, gespeicherte Energie, Ersparnis und PV-Prognose?

Dort lassen sich auch Ersparnis, Wirkungsgrad-Messung und PV-Prognose-Abgleich neu beginnen.

<p align="center"><img src="../../assets/panel-diagnose.png" alt="Diagnose: Erklärung zum Laden aus dem Netz sowie Prüfungen zu Ladestand, Preisen, Sensoren, gelerntem Verbrauch, Wirkungsgrad, gespeicherter Energie, Verlauf und PV-Prognose" width="720"></p>

### Kurzbericht fürs Forum

Brauchst du Hilfe, fang hiermit an: *Batterieplaner → Diagnose →* fast ganz unten **Kurzbericht erstellen**, dann
**Kopieren**. Schreib dann im
[Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
eine Antwort und füge den Text dort ein. Du siehst ihn vorher und kannst prüfen, was darin steht: Version, Art und Größe
deiner Anlage, Modus (z. B. Automatisch), was ausgewertet wird, Wirkungsgrad, Warnungen und wie viel du gespart hast.
Namen von Sensoren, Geräten, Personen und Orten kommen nicht vor. Der Text ist auf Englisch, damit ihn alle verstehen.

### Diagnose-Datei

Reicht der Kurzbericht nicht, fragt dich im Forum jemand nach dieser ausführlichen Datei:

*Batterieplaner → Diagnose →* ganz unten **Diagnose-Datei herunterladen**. Alternativ: *Einstellungen → Geräte &
Dienste → Smart Battery Planner →* drei Punkte beim Eintrag *→ Diagnose herunterladen*. Es ist dieselbe Datei.

Sie enthält deine Einstellungen, den aktuellen Plan, die gelernten Werte, die Bilanz und die gemessene Energie je
Leistungssensor der letzten 10 Tage. Dein Zuhause bei Tibber und die Angaben, ob jemand da ist, sind geschwärzt. Die
Namen deiner Sensoren und dein typischer Verbrauch je Stunde stehen darin.

> **Tipp:** Schick die Datei nur als private Nachricht an die Person, die dich danach fragt.
