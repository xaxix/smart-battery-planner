# FAQ – Smart Battery Planner

Antworten auf häufige Fragen und Hilfe, wenn etwas nicht passt. Installation und Einrichtung stehen auf der
[Startseite](README.de.md), alle Einzelheiten in der [Dokumentation](README.de.md#dokumentation).
Deine Frage ist nicht dabei? Stell sie im [Forum der Home-Assistant-Community](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
– die Antworten fließen hier ein.

**[Einstieg](#einstieg)**

- [Was genau macht die Integration?](#was-genau-macht-die-integration)
- [Brauche ich einen dynamischen Stromtarif?](#brauche-ich-einen-dynamischen-stromtarif)
- [Funktioniert sie ohne PV-Anlage?](#funktioniert-sie-ohne-pv-anlage)
- [Meine Batterie lässt sich nicht steuern – lohnt sich die Integration
  trotzdem?](#meine-batterie-lässt-sich-nicht-steuern--lohnt-sich-die-integration-trotzdem)
- [Welche Batterien passen?](#welche-batterien-passen)
- [Braucht die Integration eine Internetverbindung oder ein
  Konto?](#braucht-die-integration-eine-internetverbindung-oder-ein-konto)

**[Einrichtung](#einrichtung)**

- [Lohnt es sich, Wärmepumpe oder Wallbox einzutragen?](#lohnt-es-sich-wärmepumpe-oder-wallbox-einzutragen)
- [Wie spielen evcc und der Batterieplaner zusammen?](#wie-spielen-evcc-und-der-batterieplaner-zusammen)

**[Empfohlene Einstellungen](#empfohlene-einstellungen)**

**[Im Betrieb](#im-betrieb)**

- [Wie prüfe ich, ob alles richtig läuft?](#wie-prüfe-ich-ob-alles-richtig-läuft)
- [Etwas klappt nicht. Was schreibe ich ins Forum?](#etwas-klappt-nicht-was-schreibe-ich-ins-forum)
- [Wo finde ich die Diagnose-Datei?](#wo-finde-ich-die-diagnose-datei)
- [Die Bilanz passt nicht zur angezeigten Ersparnis](#die-bilanz-passt-nicht-zur-angezeigten-ersparnis)
- [Wann und wie oft wird geplant?](#wann-und-wie-oft-wird-geplant)
- [Was bedeutet der „Lade-Schwellenpreis“?](#was-bedeutet-der-lade-schwellenpreis)
- [Warum lädt die Batterie heute Nacht nicht aus dem Netz?](#warum-lädt-die-batterie-heute-nacht-nicht-aus-dem-netz)
- [Warum lädt die Batterie nicht, obwohl der Preis unter dem Lade-Schwellenpreis
  liegt?](#warum-lädt-die-batterie-nicht-obwohl-der-preis-unter-dem-lade-schwellenpreis-liegt)
- [Anwesenheit und Urlaub](#anwesenheit-und-urlaub)
- [Wie lade ich mehr, als der Plan berechnet?](#wie-lade-ich-mehr-als-der-plan-berechnet)
- [Wie genau ist meine PV-Prognose?](#wie-genau-ist-meine-pv-prognose)
- [Wie sehe ich rückblickend, wann geladen, entladen oder eingespeist
  wurde?](#wie-sehe-ich-rückblickend-wann-geladen-entladen-oder-eingespeist-wurde)
- [Wie viel bringt die Planung wirklich?](#wie-viel-bringt-die-planung-wirklich)

**[Beispiel-Automationen](#beispiel-automationen)**

- [Waschmaschine, Trockner oder Geschirrspüler zur günstigsten Zeit
  starten](#waschmaschine-trockner-oder-geschirrspüler-zur-günstigsten-zeit-starten)

**[Gut zu wissen](#gut-zu-wissen)**

**[Wenn etwas nicht passt](#wenn-etwas-nicht-passt)**

- [Die Batterie lädt viel langsamer als eingestellt](#die-batterie-lädt-viel-langsamer-als-eingestellt)
- [Was bedeuten die Hinweise unter „Reparaturen“?](#was-bedeuten-die-hinweise-unter-reparaturen)
- [Die Karte fehlt oder zeigt nach einem Update noch das alte
  Verhalten](#die-karte-fehlt-oder-zeigt-nach-einem-update-noch-das-alte-verhalten)
- [Die Karte zeigt „Noch kein Plan vorhanden“](#die-karte-zeigt-noch-kein-plan-vorhanden)
- [Meine Batterie verliert regelmäßig die Verbindung](#meine-batterie-verliert-regelmäßig-die-verbindung)
- [Die Verbrauchsprognose wirkt unpassend](#die-verbrauchsprognose-wirkt-unpassend)
- [Die Batterie entlädt, obwohl der Plan „Halten“ zeigt](#die-batterie-entlädt-obwohl-der-plan-halten-zeigt)
- [Ersparnis bleibt bei 0 oder der Wirkungsgrad fehlt](#ersparnis-bleibt-bei-0-oder-der-wirkungsgrad-fehlt)
- [Die Ersparnis wirkt zu hoch oder die Kosten der gespeicherten Energie stehen auf
  0](#die-ersparnis-wirkt-zu-hoch-oder-die-kosten-der-gespeicherten-energie-stehen-auf-0)
- [Bei negativen Börsenpreisen wird nicht geladen](#bei-negativen-börsenpreisen-wird-nicht-geladen)

---

## Einstieg

### Was genau macht die Integration?

Sie erstellt einen Fahrplan für deine Batterie: für jede Viertelstunde der nächsten bis zu 48 Stunden, ob die Batterie
**aus dem Netz lädt**, ihren Strom für später behält (im Planer heißt das **Halten**) oder das Haus **versorgt**.
Grundlage sind die Strompreise, die Vorhersage für deinen Solarstrom und dein gelernter Verbrauch. Der Plan wird alle
5 Minuten neu berechnet. Auf Wunsch setzt die Integration ihn selbst um, sonst zeigt sie ihn als Empfehlung.

Ein Beispiel mit einem sonnigen Tag:

1. **Nachts** kostet Strom 22 ct. Die Batterie lädt nur so viel, wie das Haus am teuren Morgen braucht.
2. **Morgens** kostet er 35 ct. Die Batterie versorgt das Haus.
3. **Mittags** füllt die Sonne die Batterie kostenlos auf.
4. **Abends** kostet er 38 ct. Die Batterie versorgt wieder das Haus.

### Brauche ich einen dynamischen Stromtarif?

Ja, damit es sich lohnt. Die Planung verschiebt Strom von billigen in teure Stunden, dafür muss sich der Preis im Lauf
des Tages ändern (z. B. bei Tibber oder anderen Anbietern mit Börsenpreis). Welche Preisquelle du dann wählst, steht unter
[Einrichtung](docs/de/setup.md#strompreis).

### Funktioniert sie ohne PV-Anlage?

Ja. Dann plant sie rein nach Strompreisen: günstig laden, teuer entladen. Die Felder für PV-Prognose
und PV-Erzeugung bleiben leer.

### Meine Batterie lässt sich nicht steuern – lohnt sich die Integration trotzdem?

Ja. Du siehst trotzdem den Plan, die Karten, die Ersparnis und den Wirkungsgrad und kannst danach von Hand schalten.
Die Sensoren **„Aus Netz laden“** und **„Entladen erlaubt“** kannst du in eigenen Automationen verwenden, z. B. um
eine smarte Steckdose vor dem Ladegerät zu schalten. Siehe [Nur Empfehlungen, eigene
Automationen](docs/de/devices.md#nur-empfehlungen-eigene-automationen).

### Welche Batterien passen?

Jede Batterie, deren **Ladestand** in Home Assistant als Sensor erscheint – egal über welche Integration. Damit der
Planer sie auch steuern kann, muss Home Assistant etwas an ihr einstellen können: einen Schalter, eine Leistung in
Watt oder einen Betriebsmodus. Ob es das bei dir gibt, siehst du unter *Einstellungen → Geräte & Dienste* bei deiner
Batterie. Oft genügt auch eine smarte Steckdose vor dem Ladekabel. Beispiele für verbreitete Geräte stehen unter
[Empfohlene Einstellungen](docs/de/devices.md).

### Braucht die Integration eine Internetverbindung oder ein Konto?

Die Integration selbst baut keine Verbindungen auf und braucht kein Konto. Sie nutzt nur, was in deinem Home Assistant
schon da ist. Ob Preise, PV-Prognose oder Batterie eine Cloud nutzen, hängt von den jeweiligen Integrationen ab.

---

## Einrichtung

### Lohnt es sich, Wärmepumpe oder Wallbox einzutragen?

Ja, wenn du die Leistung messen kannst. Beide verbrauchen viel und nicht jeden Tag gleich viel. Ohne Eintrag lernt
die Integration nur den Durchschnitt der letzten Wochen: An einem kalten Tag plant sie dann zu wenig, und eine
Nacht mit ladendem Auto verschiebt den Durchschnitt nach oben. Wie du sie anlegst, steht unter
[Großverbraucher](docs/de/appliances.md#großverbraucher).

### Wie spielen evcc und der Batterieplaner zusammen?

Sehr gut, mit klarer Aufteilung: **evcc steuert das Auto, der Batterieplaner die Hausbatterie.** Die Einrichtung
Schritt für Schritt steht unter [evcc](docs/de/appliances.md#evcc).

---

## Empfohlene Einstellungen

Beispiele je Gerät haben eine eigene Seite: [Empfohlene Einstellungen](docs/de/devices.md). Dort kannst du auch die
Einstellungen für dein Gerät ergänzen.

### EcoFlow PowerStream mit Delta/River (Integration `ecoflow_cloud`)

Die Einstellungen stehen unter [EcoFlow PowerStream mit
Delta/River](docs/de/devices.md#ecoflow-powerstream-mit-deltariver).

### Hybrid-Wechselrichter mit Batterie

Die Einstellungen stehen unter [Hybrid-Wechselrichter mit
Batterie](docs/de/devices.md#hybrid-wechselrichter-mit-batterie).

---

## Im Betrieb

### Wie prüfe ich, ob alles richtig läuft?

1. **Diagnose öffnen:** *Batterieplaner → Diagnose* prüft Sensoren, ihren Verlauf, den gelernten
   Verbrauch, Wirkungsgrad und PV-Prognose und erklärt den aktuellen Plan – jeweils mit einem Hinweis,
   was du ändern kannst.
2. **Karte ansehen:** Sind Preise, PV-Prognose und Ladestand zu sehen? Liegen die geplanten Ladezeiten
   (blau) in günstigen Stunden?
3. *Batterieplaner → Diagnose →* **Gelernter Verbrauch** mit deinem üblichen Tagesverbrauch vergleichen.
4. **Steuerung testen:** Modus kurz auf **„Jetzt laden“** stellen – die Batterie sollte aus dem Netz
   laden. Danach zurück auf „Automatisch“ oder „Nur empfehlen“.

> **Tipp:** Neue Einstellungen zuerst einen Tag im Modus **„Nur empfehlen“** beobachten, dann auf
> **„Automatisch“** stellen.

### Etwas klappt nicht. Was schreibe ich ins Forum?

Schreib eine Antwort im
[Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372).
Beschreibe kurz, was du erwartet hast und was stattdessen passiert. Füge dann den Kurzbericht ein: *Batterieplaner →
Diagnose → Kurzbericht erstellen → Kopieren*. Er enthält unter anderem Version, Art deiner Anlage und aktuelle
Warnungen, aber keine Namen deiner Sensoren und Geräte. Mehr dazu unter
[Kurzbericht fürs Forum](docs/de/sidebar.md#kurzbericht-fürs-forum).

### Wo finde ich die Diagnose-Datei?

*Batterieplaner → Diagnose →* ganz unten **Diagnose-Datei herunterladen**. Was darin steht, liest du unter
[Diagnose-Datei](docs/de/sidebar.md#diagnose-datei).

> **Tipp:** Schick die Datei nur als private Nachricht an die Person, die dich danach fragt. Darin stehen die Namen
> deiner Sensoren und dein typischer Verbrauch.

### Die Bilanz passt nicht zur angezeigten Ersparnis

Prüfe diese drei Punkte:

1. **Hybrid-Wechselrichter:** Steht unter *Batterieplaner → Diagnose → Sensoren* eine Warnung? Laden oder
   Entladen wird dann doppelt gezählt, oder PV-Leistung fehlt in einem der Felder. Die richtige Belegung
   zeigt [Hybrid-Wechselrichter mit Batterie](docs/de/devices.md#hybrid-wechselrichter-mit-batterie).
2. **Mindest-Preisvorteil:** Die Bilanz rechnet ihn als Verschleiß auf jede entladene kWh an, die Ersparnis
   auf den Kacheln nicht.
3. **Ladestand:** Ist die Batterie jetzt leerer als zu Beginn, zählt die Bilanz diese Energie als Kosten.

### Wann und wie oft wird geplant?

Alle 5 Minuten, zu jedem Viertelstundenwechsel und sofort, wenn der Ladestand nach einem Aussetzer
wieder vorliegt. Neue Preise (bei Tibber meist ab ca. 13 Uhr für den Folgetag) fließen automatisch ein.

### Was bedeutet der „Lade-Schwellenpreis“?

Bis zu diesem Strompreis lohnt es sich **gerade jetzt**, eine zusätzliche kWh in die Batterie zu
laden. Ein Beispiel: Heute Abend kostet Strom 38 ct. Von jeder geladenen kWh kommen 85 % wieder heraus, und 1 ct soll
mindestens übrig bleiben. Dann lohnt sich Laden bis (38 − 1) × 0,85 = rund 31 ct. Der Wert ändert sich mit Ladestand,
Preisen und Sonne.

### Warum lädt die Batterie heute Nacht nicht aus dem Netz?

Die Antwort steht unter **Batterieplaner → Diagnose → „Laden aus dem Netz – warum (nicht)?“** – mit
den Zahlen des aktuellen Plans. Die häufigsten Gründe:

- **Der Preisunterschied ist zu klein.** Beim Speichern geht Strom verloren. Lädst du für 37 ct und kommen 85 % wieder
  heraus, kostet jede kWh aus der Batterie schon 37 ÷ 0,85 = 43,5 ct. Mit dem *Mindest-Preisvorteil* von 1 ct sind es
  44,5 ct. Sind die teuren Stunden nicht teurer, spart Laden nichts.
- **Die Batterie reicht schon.** Was in den teuren Stunden gebraucht wird, ist bereits gespeichert
  oder kommt von der PV-Anlage.
- **Der gelernte Verbrauch ist zu niedrig.** Fehlt im Verlauf die Ausgangsleistung des
  Wechselrichters, sieht es so aus, als bräuchte das Haus abends nichts, während die Batterie es
  versorgt. Die Diagnose zeigt das unter *Gelernter Verbrauch* und *Verlauf für das Lernen*; siehe
  [Die Verbrauchsprognose wirkt unpassend](#die-verbrauchsprognose-wirkt-unpassend).

> **Tipp:** Willst du unabhängig von der Rechnung einmal voll laden, stelle den Modus auf **„Einmal günstig voll
> laden“** – siehe [Wie lade ich mehr, als der Plan berechnet?](#wie-lade-ich-mehr-als-der-plan-berechnet).

### Warum lädt die Batterie nicht, obwohl der Preis unter dem Lade-Schwellenpreis liegt?

Der Schwellenpreis sagt, dass sich die *nächste* kWh lohnt – der Plan wählt aber den *günstigsten*
Zeitpunkt. Liegen später noch günstigere Abschnitte, wird dort geladen. Den geplanten Zeitpunkt
zeigen der Sensor „Nächstes Netzladen“ und die Karte.

### Anwesenheit und Urlaub

Im Urlaub braucht das Haus nur die *Grundlast*, also den Strom für Kühlschrank, Router und Standby. Trägst du ein, woran
der Planer deine Abwesenheit erkennt (z. B. einen Schalter „Urlaub“), plant die Integration
dann entsprechend weniger. So geht’s: [Anwesenheit und Urlaub](docs/de/setup.md#anwesenheit-und-urlaub).

### Wie lade ich mehr, als der Plan berechnet?

Für einen einzelnen Tag stellst du den Modus auf **„Einmal günstig voll laden“**. Dauerhaft mehr Reserve bekommst du
über die Regeln der Strategie, siehe [Mehr laden, als der Plan
berechnet](docs/de/strategy.md#mehr-laden-als-der-plan-berechnet).

### Wie genau ist meine PV-Prognose?

Das zeigt die Kachel **PV-Prognose** in der Seitenleiste (und der Sensor *PV-Prognose
Treffsicherheit*): wie viel Prozent der vorhergesagten Energie tatsächlich gemessen wurden. Die
Integration vergleicht dafür jeden Tag die Prognose mit der **PV-Erzeugung** und passt sie nach
7 Tagen mit Messwerten **je Tagesstunde** an – einzelne Wolkentage fallen dabei nicht ins Gewicht.
Du musst dafür nichts tun. Ausschalten lässt es sich unter *Batterieplaner → Geräte →
PV-Anlage → Erweiterte Einstellungen → PV-Prognose automatisch anpassen*.

Weicht die Prognose dauerhaft stark ab (unter 70 % oder über 130 %, im Schnitt mindestens 0,3 kWh am Tag),
meldet Home Assistant das unter *Reparaturen*. Die 0,3 kWh kannst du an derselben Stelle unter *PV-Hinweis ab
Abweichung pro Tag* ändern. Meist fehlt dann etwas in der Einrichtung:

- **Nicht alle Modulflächen ausgewählt:** Unter *PV-Prognose* lassen sich mehrere Einträge wählen, die
  addiert werden – z. B. je ein Forecast.Solar-Eintrag für Süd- und Westdach. Gibt es einen Eintrag für
  die ganze Anlage, genügt dieser.
- **Ausrichtung, Neigung oder Leistung** stimmen in der Prognose-Integration nicht.
- **PV-Erzeugung unvollständig:** Bei mehreren Eingängen (z. B. *Solar 1* und *Solar 2*) alle auswählen.

> **Tipp:** Den *Faktor PV-Prognose* brauchst du nur, wenn die Vorhersage auch für Module gilt, die nicht an dieser
> Batterie hängen. Lädt z. B. nur die Hälfte der Anlage diese Batterie, trägst du 0,5 ein.

### Wie sehe ich rückblickend, wann geladen, entladen oder eingespeist wurde?

In der Seitenleiste unter [Verlauf & Plan](docs/de/sidebar.md#verlauf--plan).

### Wie viel bringt die Planung wirklich?

Das zeigt der Reiter [Bilanz](docs/de/sidebar.md#bilanz) in der Seitenleiste: deine Stromkosten ohne Batterie, mit einer
Batterie ohne Planung, mit einer festen Regel und mit Planung.

---

## Beispiel-Automationen

Fertige Automationen zum Kopieren – Nachrichten beim Laden, Steckdose nach Plan schalten, Ersparnis melden – stehen
unter [Beispiel-Automationen](docs/de/entities.md#beispiel-automationen).

### Waschmaschine, Trockner oder Geschirrspüler zur günstigsten Zeit starten

Dafür gibt es fertige Vorlagen (*Blueprints*) für Miele, Home Connect und alle anderen Geräte. Schritt für Schritt:
[Haushaltsgeräte](docs/de/appliances.md).

---

## Gut zu wissen

- **Geplant wird bis zum Ende der bekannten Preise.** Viele Anbieter veröffentlichen die Preise für
  morgen erst am Nachmittag; bis dahin reicht der Plan nur bis Mitternacht. **Tipp:** Die Planung
  rechnet für die Zeit danach mit einem vorsichtigen Restwert der gespeicherten Energie – du musst
  nichts tun.
- **Cloud-Zähler kommen manchmal erst später.** Manche Batterien melden geladene und entladene Energie
  nur selten, teils einmal am Tag. Ersparnis und Wirkungsgrad stimmen dann erst, wenn der Zähler
  nachgezogen hat. **Tipp:** Mit einer Mess-Steckdose vor Ladegerät bzw. Wechselrichter sind die Werte
  sofort aktuell.
- **Gesteuert wird über Home Assistant.** Die Integration schaltet die Schalter, Zahlenwerte und
  Auswahlfelder, die die Integration deiner Batterie in Home Assistant anlegt. Was dort fehlt, kann sie
  nicht steuern. **Tipp:** Ohne Steuerung gibt sie Empfehlungen, die du mit eigenen Automationen
  umsetzt (siehe [Beispiel-Automationen](docs/de/entities.md#beispiel-automationen)).
- **Lernen braucht Verlauf.** Verbrauch, PV-Abgleich und Wirkungsgrad stützen sich auf den Verlauf in
  Home Assistant. Neue Sensoren brauchen daher ein paar Tage. **Tipp:** *Batterieplaner → Diagnose*
  zeigt, wie viel Verlauf schon da ist.
- **Mehrere Batterien?** Füge den Planer für jede Batterie einmal hinzu; sie teilen sich den Stromzähler (siehe
  [Mehrere Batterien](docs/de/multiple-batteries.md)).

---

## Wenn etwas nicht passt

### Die Batterie lädt viel langsamer als eingestellt

Meist ist die Batterie gerade **offline** (bei Cloud-Geräten wie EcoFlow: keine WLAN-Verbindung zur
Batterie, auch wenn die App den Wechselrichter noch erreicht). Die Integration kann dann die
Ladeleistung nicht einstellen; schaltet sie die Steckdose vor dem Ladegerät ein, lädt die Batterie mit
ihrer **zuletzt gespeicherten** Leistung – oft nur dem Minimum, z. B. 200 W.

Die Integration erkennt das: Sie misst die tatsächliche Ladeleistung an der Steckdose (*AC-Ladeleistung
der Batterie*) und plant damit, lädt also entsprechend länger. Die *Diagnose* zeigt dann „Die
Ladeleistung lässt sich gerade nicht einstellen … gemessenen 205 W“. Abhilfe:

- Die Batterie wieder verbinden – z. B. an der Batterie kurz die IoT/WLAN-Taste drücken oder sie aus-
  und wieder einschalten.
- Ist ein *Schalter Netzladen* eingetragen (z. B. die Steckdose vor dem Ladegerät), hält die Integration
  die Ladeleistung ohnehin dauerhaft auf dem eingestellten Maximum – die Batterie merkt sich den Wert,
  und nach einem Verbindungsabbruch lädt sie trotzdem schnell. Ohne Schalter startet und stoppt die
  Ladeleistung selbst das Laden; dann in der App des Herstellers einen hohen Wert einstellen.

### Was bedeuten die Hinweise unter „Reparaturen“?

Smart Battery Planner prüft laufend, ob die Batterie tut, was geplant ist, und meldet Probleme unter
*Einstellungen → Reparaturen* (und in der *Diagnose*). Alle Hinweise verschwinden von selbst, sobald
es wieder passt:

| Hinweis | Bedeutung und was hilft |
|---|---|
| **Laden geplant, aber es fließt kein Strom** | Seit 10 Minuten soll aus dem Netz geladen werden, die Steckdose vor dem Ladegerät misst aber kaum Strom. Steckdose von Hand ausgeschaltet? Ladegerät aus? Batterie offline? |
| **Batterie soll halten, gibt aber Strom ab** | Der Wechselrichter gibt mehr ab, als die PV erzeugt – meist hängt die Entladeleistung noch auf einem alten Wert, weil das Gerät offline war. Passiert es nur bei Sonne, siehe [Die Batterie entlädt, obwohl der Plan „Halten“ zeigt](#die-batterie-entlädt-obwohl-der-plan-halten-zeigt). |
| **Geräte-Integration nicht geladen** | Die Integration deiner Batterie oder deines Wechselrichters ist nach einem Neustart nicht hochgekommen (z. B. EcoFlow Cloud). *Beheben* lädt sie neu. |
| **PV-Prognose weicht stark ab** | Seit Wochen kommt viel mehr oder weniger Solarstrom als vorhergesagt, siehe [Wie genau ist meine PV-Prognose?](#wie-genau-ist-meine-pv-prognose) |
| **Steuerung schlägt fehl** | Eine Entität lässt sich seit 20 Minuten nicht steuern; der Hinweis nennt sie. |

Die ersten beiden prüft die Integration nur mit den passenden Sensoren (*AC-Ladeleistung der Batterie*
bzw. *Wechselrichter-Ausgangsleistung*).

### Die Karte fehlt oder zeigt nach einem Update noch das alte Verhalten

Nach jedem Update **Home Assistant neu starten** – erst dann lädt die neue Version und meldet die
Karte an. Danach die **Seite neu laden**, damit auch die neue Fassung der Karte geladen wird: im
Browser neu laden, in der App den Frontend-Cache zurücksetzen (Einstellungen → Companion App →
Debugging).

> **Tipp:** Fehlt nach einem Update eine neue Funktion der Karte – etwa der durchgehende
> Ladestand-Verlauf oder neue Optionen im Karteneditor –, liegt es fast immer am Cache.

### Die Karte zeigt „Noch kein Plan vorhanden“

Der Grund steht in Klammern dahinter:

- **(no_prices):** Es kommen gerade keine Strompreise an. Prüfe unter *Einstellungen → Geräte & Dienste*, ob deine
  Preisquelle (z. B. Tibber) einen Fehler zeigt.
- **(soc_unavailable):** Die Batterie meldet keinen Ladestand, und er lässt sich auch nicht schätzen – siehe
  [Meine Batterie verliert regelmäßig die Verbindung](#meine-batterie-verliert-regelmäßig-die-verbindung).

Kurze Aussetzer überbrückt die Integration mit dem letzten bekannten Ladestand; sobald der Sensor
wieder einen Wert liefert, wird sofort neu geplant. Die Karte nutzt den Sensor **„Aktion“** der
Integration – ist ein anderer Sensor desselben Geräts gewählt, findet sie ihn selbst.

### Meine Batterie verliert regelmäßig die Verbindung

Die Planung läuft trotzdem weiter. Am meisten hilft es, einen zweiten Ladestand-Sensor einzutragen und das Schätzen
eingeschaltet zu lassen (*Batterieplaner → Geräte → Batterie → Erweiterte Einstellungen*). Im Einzelnen:

1. **Zweiter Ladestand-Sensor**, z. B. der Ladestand aus Sicht des Wechselrichters.
   Solange der erste Sensor in den letzten 30 Minuten gemeldet hat, gilt er; sonst der zuletzt gemeldete Wert – ein
   Cloud-Gerät, das nach einem Verbindungsabbruch seinen alten Wert stehen lässt, fällt so auf. Ein Wert von 0 vom
   zweiten Sensor gilt als „offline“.
2. **Ladestand bei Ausfällen schätzen**: Fehlt jeder aktuelle Wert, rechnet die Integration den Ladestand bis zu 12
   Stunden aus den gemessenen Leistungen weiter – AC-Ladeleistung der Batterie, Wechselrichter-Ausgang und
   PV-Erzeugung. Lokal messende Sensoren wie smarte Steckdosen eignen sich dafür besonders. Sobald wieder ein echter
   Wert kommt, wird abgeglichen und sofort neu geplant.
3. **Veraltete Werte erkennen:** Wurde ein Wert länger als 30 Minuten nicht gemeldet und zeigt die
   Energiebilanz inzwischen eine deutliche Änderung, nutzt die Integration die Schätzung.
4. **Kein Wert:** Fehlt jeder Ladestand (etwa nach einem Neustart, während eine leere Batterie offline
   ist), plant die Integration, als wäre die Batterie leer. Geladen wird also weiter, wenn es sich
   lohnt – viele Geräte, die sich bei 0 % abschalten, melden sich dadurch wieder.

> **Tipp für Batterien, die sich bei 0 % abschalten** (z. B. EcoFlow Delta): Schalte in der Seitenleiste unter
> *Batterieplaner → Geräte → Batterie → Erweiterte Einstellungen* die Option **„Batterie bei Verbindungsverlust
> aufwecken“** ein. Hat die Integration keinen echten Ladestand – nach einem Neustart oder wenn nicht einmal die
> Schätzung reicht –, schaltet sie nach 10 Minuten für 20 Sekunden das Netzladen ein; die Batterie meldet sich dann
> meist wieder. Eigene Automationen dafür sind nicht mehr nötig. Den **minimalen Ladestand** in der Integration und in
> der App des Herstellers dafür auf **0 %** lassen: Bleibt die Batterie bei z. B. 5 % eingeschaltet, startet ihr WLAN
> nicht neu und die Verbindung kommt oft nicht zurück.

Welchen Ladestand die Integration gerade verwendet und woher er kommt, zeigen die Kachel *Ladestand* und die *Diagnose*.

**Nur für eigene Automationen:** Der Sensor **„Ladestand (Planung)“** nennt die Quelle im Attribut `source`: `sensor`
(Ladestand-Sensor), `fallback` (zweiter Sensor), `estimated` (geschätzt), `stale` (letzter Wert, kurz überbrückt) oder
`assumed` (kein Wert, als leer angenommen). Den gleichen Stand zeigt das Attribut `status` des Sensors „Aktion“
(`soc_fallback`, `soc_estimated`, `soc_stale`, `soc_assumed`).

> **Tipp:** „Ladestand (Planung)“ eignet sich auch für eigene Dashboards und Automationen – er läuft
> weiter, wenn die Batterie die Verbindung verliert. Die Dashboard-Karte zeichnet daraus den heutigen
> Verlauf.

### Die Verbrauchsprognose wirkt unpassend

Der Hausverbrauch wird gelernt als *Netzleistung + Wechselrichter-Ausgangsleistung −
AC-Ladeleistung der Batterie*. Damit die Rechnung stimmt:

- Die **Netzleistung** misst den ganzen Haushalt am Hauptzähler und wird bei Einspeisung negativ –
  oder Bezug und Einspeisung stehen als zwei Sensoren in *Netzleistung* und *Einspeiseleistung*.
- Bei **Wechselrichter-Ausgangsleistung** stehen alle Wechselrichter, die ins Haus speisen.
- Bei **AC-Ladeleistung** steht, was Batterien aus der Steckdose ziehen.
- Alle diese Sensoren haben einen **Verlauf** in Home Assistant. Stunden, in denen einer fehlt, lässt
  die Integration beim Lernen aus. Wie viel Verlauf vorhanden ist, zeigt *Batterieplaner → Diagnose →
  Verlauf für das Lernen*. Hat ein Sensor gar keinen Verlauf (z. B. eine lange nicht verfügbare
  Mess-Steckdose), wähle einen anderen Sensor für denselben Wert – etwa die Ausgangsleistung, die der
  Wechselrichter selbst meldet.

Die Prognose nutzt die Langzeitstatistik der letzten 28 Tage (einstellbar unter *Lernzeitraum*) und
wird täglich neu berechnet. Ab zwei Wochen Daten unterscheidet sie nach Wochentagen; vorher nutzt sie
einen Tagesverlauf für alle Tage und für fehlende Stunden die *Grundlast* (Standard 300 W).

Schwankt der Verbrauch stark, weil eine Wärmepumpe oder ein Elektroauto dazugehört, trage sie als
[Großverbraucher](#lohnt-es-sich-wärmepumpe-oder-wallbox-einzutragen) ein.

### Die Batterie entlädt, obwohl der Plan „Halten“ zeigt

Beim Halten gibt die Batterie nichts ab, nur Solarstrom geht weiter ins Haus. Entlädt sie trotzdem, prüfe diese
Punkte:

- **Passiert es nur bei Sonne?** Prüfe unter *Batterieplaner → Geräte → PV-Anlage* die Antwort auf „Begrenzt die
  Entladeleistung auch diesen Solarstrom?“, eventuell unter *Erweiterte Einstellungen*. Haben die Module einen eigenen
  Wechselrichter, muss dort *Nein* stehen. Bei *Ja* oder *Weiß ich nicht* kann die Batterie so viel abgeben, wie die
  Module erzeugen. Mehr dazu unter [Solarstrom beim Halten](docs/de/devices.md#solarstrom-beim-halten).
- **Hersteller-App:** Eine Nulleinspeisung oder ein verknüpfter Smartmeter in der App des Herstellers
  (z. B. EcoFlow) stellt die Abgabe selbst ein. Verknüpfung bzw. Regelung dort ausschalten.
- **Eigene Automationen** für die Nulleinspeisung, die dieselbe Entität setzen, abschalten.
- **Entladeleistung steht auf „unbekannt“:** Cloud-Geräte melden eine Einstellung oft erst, wenn sie
  sich ändert – nach einem Neustart von Home Assistant ist sie dann „unbekannt“, das Gerät arbeitet mit
  dem alten Wert weiter. Die Integration schreibt den Sollwert in diesem Fall trotzdem (höchstens alle
  5 Minuten), bis das Gerät antwortet. Steht die Entität auf „nicht verfügbar“, ist das Gerät selbst
  nicht erreichbar.

> **Tipp:** Im Logbuch der Entladeleistung (z. B. *Custom Load Power*) siehst du, wer schreibt: Die
> Integration ändert den Wert höchstens im eingestellten Mindestabstand (Standard 30 s). Ändert er sich
> viel häufiger, regelt ein anderes System mit.

### Ersparnis bleibt bei 0 oder der Wirkungsgrad fehlt

Die **Ersparnis** braucht die **Energiezähler „geladen“ und „entladen“** der Batterie (*Batterieplaner → Geräte →
Batterie → Erweiterte Einstellungen*) – Sensoren in kWh, die nur ansteigen. Sie zählt, sobald die Batterie nach der
Einrichtung Energie abgibt.

Beim **Wirkungsgrad** musst du nichts tun, außer etwas zu warten: Der erste Wert kommt meist, wenn die Batterie ein- bis
zweimal voll und wieder leer war. Bis dahin rechnet der Planer mit dem eingetragenen Wert. So läuft die Messung im
Einzelnen:

Den Wirkungsgrad misst die Integration bevorzugt an deinen **Mess-Steckdosen**: Sind
*AC-Ladeleistung der Batterie* (Steckdose vor dem Ladegerät) und *Wechselrichter-Ausgangsleistung*
eingetragen, vergleicht sie, was aus dem Netz hineingeht und was am Wechselrichter wieder herauskommt –
abzüglich der PV-Erzeugung. Das ist genauer als die Zähler der Batterie, die Verluste im Ladegerät oft
nicht mitzählen. Ohne Steckdosen nutzt sie die Energiezähler der Batterie.

- Ein Messwert entsteht, wenn die Batterie einen Ladestand erneut erreicht und dazwischen mindestens die
  halbe nutzbare Kapazität geladen und entladen hat – meist nach ein bis zwei vollen Zyklen.
- Durchläufe mit nennenswerter Sonne (mehr als ein Zehntel der geladenen Energie) werden übersprungen,
  weil sich PV- und Batteriestrom am Wechselrichter nicht sauber trennen lassen. Im Winter geht es daher
  meist schneller als im Sommer. Bei einem Hybrid-Wechselrichter mit eingetragener *Batterieleistung* stört
  die Sonne nicht.
- Den Stand siehst du in der Seitenleiste auf der Kachel *Gemessener Wirkungsgrad*. Vor der ersten Messung steht dort
  „wird gemessen“ und z. B. „erste Messung zu 60 % fertig“. Nach der ersten Messung steht dort ihr Wert mit „vorläufig
  (1 von 3 Messungen)“ – genutzt wird er ab der dritten – und wie weit die nächste ist. Bei 100 % fehlt nur noch, dass
  die Batterie wieder auf den Ladestand vom Beginn kommt.
- Bis zum dritten Messwert plant die Integration mit dem eingetragenen Wirkungsgrad, danach mit dem
  mittleren Wert der letzten fünf Messungen.
- Einzelne Messungen können niedriger ausfallen, wenn die Batterie langsam über ein bis zwei Tage
  entlädt: Wechselrichter arbeiten bei kleiner Leistung ungünstiger. Solche Ausreißer
  zählen kaum.
- **Standby-Verbrauch:** Batterie und Wechselrichter ziehen auch im Leerlauf ein paar Watt (bei EcoFlow
  Delta und PowerStream zusammen oft 10–20 W). Die Integration misst das getrennt – wie viel Ladestand
  die Batterie verliert, während sie weder lädt noch einspeist und keine Sonne scheint – und zeigt es in
  der *Diagnose* unter *Wirkungsgrad*. Der Standby-Verbrauch zählt dann nicht mehr zum Wirkungsgrad,
  sondern wird als fester Verbrauch eingeplant. Für den ersten Wert braucht sie rund 12 Stunden
  Leerlauf, meist zwei bis drei Nächte. Messwerte des Wirkungsgrads von vorher enthalten den
  Standby-Verbrauch noch; wer sie loswerden will, misst danach den Wirkungsgrad neu (Tipp unten).

### Die Ersparnis wirkt zu hoch oder die Kosten der gespeicherten Energie stehen auf 0

Meist aktualisiert die Batterie ihre Zähler für geladene und entladene Energie nur selten – die
EcoFlow-Cloud zum Beispiel einmal am Tag um Mitternacht. Die *Diagnose* zeigt das unter *Gespeicherte
Energie & Ersparnis*. Die Integration gleicht das aus: Netzladen zählt sofort über den Zähler für
Netzladen (z. B. die Mess-Steckdose vor der Batterie), Entladen über den sinkenden Ladestand.

> **Tipp:** Waren die Werte durch eine frühere Einrichtung verfälscht, setze sie unter **Batterieplaner →
> Diagnose → „Ersparnis zurücksetzen“** auf null (oder mit dem gleichnamigen Knopf beim Gerät). Die
> gespeicherte Energie und ihre Kosten bleiben erhalten. Genauso beginnst du dort die Messung des
> Wirkungsgrads oder den Abgleich der PV-Prognose neu – nach einem Wechsel der zugehörigen Sensoren
> passiert das automatisch.

### Bei negativen Börsenpreisen wird nicht geladen

Die Option „Bei negativen Preisen voll laden“ richtet sich nach dem **Preis, den die Integration
erhält**. Endkundenpreise inklusive Netzentgelten und Steuern (z. B. Tibber) bleiben meist positiv,
auch wenn der Börsenpreis negativ ist. Für „besonders günstig“ eignet sich die Schwelle **„Immer
laden unter“** (Bereich *Strategie*).
