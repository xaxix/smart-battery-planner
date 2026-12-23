# FAQ – Smart Battery Planner

Antworten auf häufige Fragen und empfohlene Einstellungen für verbreitete Geräte.
Grundlagen zu Installation und Einrichtung stehen in der [README](README.md).
Deine Frage ist nicht dabei? Stell sie im [Forum der Home-Assistant-Community](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372) – die Antworten
fließen hier ein.

**Einstieg**
- [Was genau macht die Integration?](#was-genau-macht-die-integration)
- [Brauche ich einen dynamischen Stromtarif?](#brauche-ich-einen-dynamischen-stromtarif)
- [Funktioniert sie ohne PV-Anlage?](#funktioniert-sie-ohne-pv-anlage)
- [Meine Batterie lässt sich nicht steuern – lohnt sich die Integration trotzdem?](#meine-batterie-lässt-sich-nicht-steuern--lohnt-sich-die-integration-trotzdem)
- [Welche Batterien passen?](#welche-batterien-passen)
- [Braucht die Integration eine Internetverbindung oder ein Konto?](#braucht-die-integration-eine-internetverbindung-oder-ein-konto)

**Einrichtung**
- [Wie finde ich die richtige Entität für ein Feld?](#wie-finde-ich-die-richtige-entität-für-ein-feld)
- [Welche Kapazität und Leistung trage ich ein?](#welche-kapazität-und-leistung-trage-ich-ein)
- [Was ist bei der Netzleistung zu beachten?](#was-ist-bei-der-netzleistung-zu-beachten)
- [Wie funktioniert die Modus-Auswahl?](#wie-funktioniert-die-modus-auswahl)
- [Meine Batterie hängt an einer Mess-Steckdose – wo trage ich sie ein?](#meine-batterie-hängt-an-einer-mess-steckdose--wo-trage-ich-sie-ein)
- [Wie ändere ich Einstellungen später?](#wie-ändere-ich-einstellungen-später)
- [Lohnt es sich, Wärmepumpe oder Wallbox einzutragen?](#lohnt-es-sich-wärmepumpe-oder-wallbox-einzutragen)
- [Wie spielen evcc und der Batterieplaner zusammen?](#wie-spielen-evcc-und-der-batterieplaner-zusammen)
- [Empfohlene Einstellungen je Gerät](#empfohlene-einstellungen)

**Im Betrieb**
- [Wie prüfe ich, ob alles richtig läuft?](#wie-prüfe-ich-ob-alles-richtig-läuft)
- [Wann und wie oft wird geplant?](#wann-und-wie-oft-wird-geplant)
- [Was bedeutet der „Lade-Schwellenpreis“?](#was-bedeutet-der-lade-schwellenpreis)
- [Warum lädt die Batterie heute Nacht nicht aus dem Netz?](#warum-lädt-die-batterie-heute-nacht-nicht-aus-dem-netz)
- [Warum lädt die Batterie nicht, obwohl der Preis unter dem Lade-Schwellenpreis liegt?](#warum-lädt-die-batterie-nicht-obwohl-der-preis-unter-dem-lade-schwellenpreis-liegt)
- [Wie lade ich mehr, als der Plan berechnet?](#wie-lade-ich-mehr-als-der-plan-berechnet)
- [Anwesenheit und Urlaub](#anwesenheit-und-urlaub)
- [Wie genau ist meine PV-Prognose?](#wie-genau-ist-meine-pv-prognose)
- [Was zeigt die rechte Achse der Karte (kW)?](#was-zeigt-die-rechte-achse-der-karte-kw)
- [Wie passe ich die Karte an?](#wie-passe-ich-die-karte-an)
- [Was zeigt die Linie „Kosten gespeicherte Energie“?](#was-zeigt-die-linie-kosten-gespeicherte-energie)
- [Wie sehe ich rückblickend, wann geladen, entladen oder eingespeist wurde?](#wie-sehe-ich-rückblickend-wann-geladen-entladen-oder-eingespeist-wurde)
- [Wie wird die Ersparnis berechnet?](#wie-wird-die-ersparnis-berechnet)
- [Wie viel bringt die Planung wirklich?](#wie-viel-bringt-die-planung-wirklich)

**Beispiel-Automationen**
- [Nachricht, wenn aus dem Netz geladen wird](#nachricht-wenn-aus-dem-netz-geladen-wird)
- [Abends ankündigen, wann nachts geladen wird](#abends-ankündigen-wann-nachts-geladen-wird)
- [Steckdose vor dem Ladegerät schalten](#steckdose-vor-dem-ladegerät-schalten)
- [Nachricht, wenn die Batterie keinen Ladestand mehr liefert](#nachricht-wenn-die-batterie-keinen-ladestand-mehr-liefert)
- [Ersparnis des Tages melden](#ersparnis-des-tages-melden)
- [Waschmaschine, Trockner oder Geschirrspüler zur günstigsten Zeit starten](#waschmaschine-trockner-oder-geschirrspüler-zur-günstigsten-zeit-starten)

**Gut zu wissen**
- [Was du von der Integration erwarten kannst](#gut-zu-wissen)

**Wenn etwas nicht passt**
- [Die Batterie lädt viel langsamer als eingestellt](#die-batterie-lädt-viel-langsamer-als-eingestellt)
- [Was bedeuten die Hinweise unter „Reparaturen“?](#was-bedeuten-die-hinweise-unter-reparaturen)
- [Die Karte fehlt oder zeigt nach einem Update noch das alte Verhalten](#die-karte-fehlt-oder-zeigt-nach-einem-update-noch-das-alte-verhalten)
- [Die Karte zeigt „Noch kein Plan vorhanden“](#die-karte-zeigt-noch-kein-plan-vorhanden)
- [Meine Batterie verliert regelmäßig die Verbindung](#meine-batterie-verliert-regelmäßig-die-verbindung)
- [Die Verbrauchsprognose wirkt unpassend](#die-verbrauchsprognose-wirkt-unpassend)
- [Die Batterie entlädt, obwohl der Plan „Halten“ zeigt](#die-batterie-entlädt-obwohl-der-plan-halten-zeigt)
- [Ersparnis bleibt bei 0 oder der Wirkungsgrad fehlt](#ersparnis-bleibt-bei-0-oder-der-wirkungsgrad-fehlt)
- [Die Ersparnis wirkt zu hoch oder die Kosten der gespeicherten Energie stehen auf 0](#die-ersparnis-wirkt-zu-hoch-oder-die-kosten-der-gespeicherten-energie-stehen-auf-0)
- [Bei negativen Börsenpreisen wird nicht geladen](#bei-negativen-börsenpreisen-wird-nicht-geladen)
- [Ich habe mehrere Batterien an einem Zähler](#ich-habe-mehrere-batterien-an-einem-zähler)

---

## Einstieg

### Was genau macht die Integration?

Sie erstellt einen Fahrplan für deine Batterie: für jede Viertelstunde der nächsten bis zu 48 Stunden,
ob die Batterie **aus dem Netz lädt**, ihre Energie **hält** oder das Haus **versorgt**. Grundlage sind
die Strompreise, die PV-Prognose und dein gelernter Verbrauch. Der Plan wird alle 5 Minuten neu
berechnet. Auf Wunsch setzt die Integration ihn selbst um, sonst zeigt sie ihn als Empfehlung.

Ein Beispiel: Nachts kostet Strom 22 ct, abends 38 ct, morgen Mittag scheint die Sonne. Die Integration
lädt nachts nur so viel, wie bis zum Mittag gebraucht wird, hält die Energie für den teuren Abend
zurück und überlässt das Auffüllen der Sonne.

### Brauche ich einen dynamischen Stromtarif?

Die Planung lebt von wechselnden Preisen – am meisten bringt sie mit einem Tarif, dessen Preis sich
stündlich oder viertelstündlich ändert (z. B. Tibber oder andere Anbieter mit Börsenpreis). Als
Preisquelle eignen sich die Tibber-Integration, Nord Pool oder jeder Sensor mit Preisvorschau in den
Attributen (z. B. EPEX Spot, ENTSO-E).

### Funktioniert sie ohne PV-Anlage?

Ja. Dann plant sie rein nach Strompreisen: günstig laden, teuer entladen. Die Felder für PV-Prognose
und PV-Erzeugung bleiben leer.

### Meine Batterie lässt sich nicht steuern – lohnt sich die Integration trotzdem?

Ja. Ohne Steuer-Entitäten arbeitet sie im Empfehlungsmodus: Plan, Karte, Ersparnis und Wirkungsgrad
stehen trotzdem zur Verfügung. Die Binärsensoren **„Aus Netz laden“** und **„Entladen erlaubt“**
kannst du in eigenen Automationen verwenden, z. B. um eine smarte Steckdose vor dem Ladegerät zu
schalten. Siehe [Nur Empfehlungen, eigene Automationen](#nur-empfehlungen-eigene-automationen).

### Welche Batterien passen?

Jede Batterie, deren **Ladestand** in Home Assistant als Sensor erscheint – egal über welche
Integration. Für die automatische Steuerung braucht die Batterie zusätzlich Entitäten, mit denen Home
Assistant sie schalten kann: einen Schalter, eine Leistungs-Zahl (`number`) oder eine Modus-Auswahl
(`select`). Beispiele für verbreitete Geräte stehen unter
[Empfohlene Einstellungen](#empfohlene-einstellungen).

### Braucht die Integration eine Internetverbindung oder ein Konto?

Die Integration selbst baut keine Verbindungen auf und braucht kein Konto. Sie liest Entitäten aus
deinem Home Assistant und ruft die Preis-Aktionen deiner Preisintegration (z. B. Tibber) auf. Ob
Preise, PV-Prognose oder Batterie eine Cloud nutzen, hängt von den jeweiligen Integrationen ab.

---

## Einrichtung

### Wie finde ich die richtige Entität für ein Feld?

Der Assistent schlägt passende Entitäten vor – am treffsichersten, wenn du im ersten Schritt
**Deine Anlage** die Integrationen und Mess-Steckdosen angibst. Zum Prüfen: *Einstellungen → Geräte &
Dienste → Entitäten* öffnen und nach dem Gerät suchen. Die Einheit hilft bei der Zuordnung:

| Feld | Einheit | Woran du sie erkennst |
|---|---|---|
| Ladestand | % | Wert zwischen 0 und 100, steigt beim Laden |
| Netzleistung, Wechselrichter-Ausgang, PV-Erzeugung | W oder kW | ändert sich laufend |
| Energiezähler geladen / entladen | kWh oder Wh | steigt nur an, wird nie kleiner |
| Ladeleistung, Entladeleistung (Steuerung) | W | eine einstellbare Zahl (`number`) |
| Schalter Netzladen | – | `switch` mit an/aus |
| Modus-Auswahl | – | `select` mit mehreren Optionen |

### Welche Kapazität und Leistung trage ich ein?

- **Nutzbare Kapazität:** die Energie, die du der Batterie entnehmen kannst, laut Datenblatt (z. B.
  2,0 kWh). Bei mehreren gekoppelten Akkus die Summe.
- **Max. Ladeleistung aus dem Netz:** mit welcher Leistung die Batterie aus der Steckdose lädt bzw.
  welche Ladeleistung du einstellst (z. B. 800 W).
- **Max. Entladeleistung:** wie viel die Batterie bzw. der Wechselrichter höchstens ins Haus abgibt
  (z. B. 800 W bei einem Balkonkraftwerk).

> **Tipp:** Lädt dein Akku kurz vor voll langsamer, trage einen etwas niedrigeren maximalen Ladestand
> ein (unter „Erweitert“) – dann passt der Plan besser zur echten Ladekurve.

### Was ist bei der Netzleistung zu beachten?

Die Netzleistung misst den **ganzen Haushalt am Hauptzähler**: positiv bei Bezug aus dem Netz, negativ
bei Einspeisung. Liefert dein Zähler Bezug und Einspeisung als zwei getrennte Sensoren, trägst du den
Bezug bei *Netzleistung* und die Einspeisung unter „Erweitert“ bei *Einspeiseleistung* ein.

Den Verbrauch lernt die Integration aus der Langzeitstatistik dieses Sensors. Die führt Home Assistant
für alle Leistungssensoren mit Messwert-Statistik – das sind fast alle Zähler-Integrationen.

### Meine Batterie hängt an einer Mess-Steckdose – wo trage ich sie ein?

Eine smarte Steckdose vor dem Ladeeingang der Batterie (z. B. Shelly Plug) ist sehr nützlich und
liefert gleich mehrere Werte (im
[Schaubild der README](README.md#typische-installation--wo-trage-ich-was-ein) die Nummer 2):

| Wert der Steckdose | Feld | Bereich |
|---|---|---|
| Schalter | *Schalter Netzladen* | Batterie-Steuerung |
| Leistung (W) | *AC-Ladeleistung der Batterie* | Messung & Prognose → „Erweitert“ |
| Energie (kWh) | *Aus dem Netz geladene Energie* | Messung & Prognose → „Erweitert“ |

Die Leistung sorgt dafür, dass Netzladen nicht als Hausverbrauch gelernt wird, und hilft beim
Schätzen des Ladestands. Mit dem Energiezähler teilt die Integration die Ersparnis genau in
„günstiges Netzladen“ und „PV“ auf.

> **Tipp:** Liefert die Steckdose keinen Energiezähler, legst du ihn mit dem Helfer *Integral*
> (Riemann-Summe) aus der Leistung an.

Die Energiezähler *Batterie geladene / entladene Energie* kommen dagegen von der Batterie selbst:
Sie zählen alles, was hinein- und herausgeht – auch PV.

### Wie funktioniert die Modus-Auswahl?

Viele Batterien und Wechselrichter haben einen Betriebsmodus, z. B. „Eigenverbrauch“, „Zwangsladen“
oder „Backup“. Trägst du diese Auswahl im Bereich *Batterie-Steuerung* ein, fragt der nächste Schritt,
welche Option zu welcher Aktion gehört:

| Aktion der Integration | typische Option |
|---|---|
| Aus Netz laden | Zwangsladen, Netzladen, „Prioritize storage“ |
| Halten | Standby, Backup, Speichern – oder Eigenverbrauch, wenn eine Entladeleistung gesteuert wird |
| Entladen | Eigenverbrauch, „Prioritize supply“ |
| PV einspeisen | wie Entladen (oder leer lassen) |

Die Integration stellt den Modus dann passend zur geplanten Aktion um. Nimm für *Halten* keine Option,
die das Laden aus dem Netz erzwingt. Gibt es keine passende, lass das Feld leer: Nach dem Laden
schaltet der Planer dann zurück auf die Option für *Entladen*.

### Wie ändere ich Einstellungen später?

Am einfachsten über die Seitenleiste: **Batterieplaner → Einstellungen** zeigt alle Felder auf einer
Seite, nach Themen geordnet (Batterie, Laden aus dem Netz, Entladen & Wechselrichter, Stromzähler &
Verbrauch, PV & Prognose, Strompreis, Strategie); jeder Bereich wird einzeln gespeichert. Alternativ:
*Einstellungen → Geräte & Dienste → Smart Batterieplaner → Konfigurieren* öffnet ein Menü mit allen
Bereichen. Bereich wählen, anpassen, zurück im Menü **Speichern** wählen. **Anlage & Assistent**
stellt die Fragen zur Anlage erneut und erkennt die Entitäten neu. Selten benötigte Felder
stehen im eingeklappten Abschnitt **„Erweitert“**, die Netzsignal-Einstellungen im Bereich *Strategie*
unter **„Netzdienliches Laden“**.

### Lohnt es sich, Wärmepumpe oder Wallbox einzutragen?

Ja, wenn du die Leistung messen kannst. Beide verbrauchen viel und nicht jeden Tag gleich viel. Ohne Eintrag lernt
die Integration nur den Durchschnitt der letzten Wochen: An einem kalten Tag plant sie dann zu wenig, und eine
Nacht mit ladendem Auto verschiebt den Durchschnitt nach oben.

1. *Einstellungen → Geräte & Dienste → Smart Battery Planner → Großverbraucher hinzufügen*.
2. *Art* wählen und, falls vorhanden, das *Gerät*.
3. *Leistung* prüfen: Der Sensor misst nur diesen Verbraucher, in W oder kW.
4. Bei der Wärmepumpe einen *Wetterdienst* wählen. Hast du einen eigenen Außenfühler, trage ihn bei
   *Außentemperatur* ein, dann lernt die Integration sofort aus den gespeicherten Monaten.

Unter **Batterieplaner → Geräte** siehst du den erwarteten Verbrauch der nächsten 24 Stunden, unter *Diagnose*,
wie weit das Lernen ist und wie gut die Vorhersage zuletzt gepasst hat.

### Wie spielen evcc und der Batterieplaner zusammen?

Sehr gut, mit klarer Aufteilung: **evcc steuert das Auto, der Batterieplaner die Hausbatterie.**

1. evcc einrichten und in HACS die Integration *evcc* ([ha-evcc](https://github.com/marq24/ha-evcc)) installieren.
2. Beim Batterieplaner *Großverbraucher hinzufügen → Wallbox* wählen und als *Gerät* deinen Ladepunkt aus evcc.
   Leistung, geplanter Ladebeginn, geplantes Ladeende und Restenergie werden dann ausgefüllt.
3. In evcc die Steuerung der Hausbatterie ausschalten (Entladesperre, Netzladen, Optimierer). Sonst arbeiten beide
   gegeneinander. Die Diagnose des Batterieplaners weist darauf hin, wenn sie noch an ist.

Legst du in evcc einen Ladeplan an, rechnet der Batterieplaner das Laden mit ein. Fehlt einer der Sensoren, ist er
in Home Assistant oft nur deaktiviert: beim Gerät einschalten, dann über *Großverbraucher ändern* auswählen.

---

## Empfohlene Einstellungen

Die folgenden Beispiele zeigen, welche Art von Entität in welches Feld gehört. Geräte anderer
Hersteller richtest du nach demselben Muster ein.

### EcoFlow PowerStream mit Delta/River (Integration `ecoflow_cloud`)

Diese Installation zeigt auch das [Schaubild in der README](README.md#typische-installation--wo-trage-ich-was-ein).

**Antworten im Assistenten:** *Powerstation oder Akku mit Mikro-Wechselrichter*, Integration der
Batterie *EcoFlow Cloud*, Integration des Stromzählers z. B. *Shelly*, Mess-Steckdose vor der
Batterie und Mess-Steckdose am Wechselrichter auswählen. Danach sind die Felder unten vorbelegt.

**Batterie**

| Feld | Entität |
|---|---|
| Batterie-Ladestand | *Main Battery Level* der Delta/River |
| Zweiter Ladestand-Sensor | *Battery Charge* des PowerStream |
| Ladestand bei Ausfällen schätzen | an |
| Minimaler Ladestand | 0 % – in der EcoFlow-App ebenfalls 0 % (siehe unten) |
| Batterie bei Verbindungsverlust aufwecken | an (schaltet die Delta/River bei 0 % wieder ein) |

Die Delta/River verliert gelegentlich die Cloud-Verbindung und lässt dann ihren alten Wert stehen. Mit
dem PowerStream als zweitem Sensor nutzt die Integration den Wert der Delta/River, solange diese
meldet, und springt auf den PowerStream, wenn die Delta/River länger als 30 Minuten schweigt; nachts,
wenn auch der PowerStream offline ist (er meldet dann 0), rechnet sie den Ladestand aus den
Steckdosen-Messungen weiter.

**Warum 0 % als minimaler Ladestand?** Eine Delta/River, die ihre Cloud-Verbindung verloren hat, findet
oft erst wieder ins WLAN, wenn sie sich einmal ganz abschaltet und neu startet. Mit einem minimalen
Ladestand (z. B. 5 %) bleibt sie eingeschaltet, aber offline – und kommt nicht zurück. Bei 0 % läuft sie
leer, schaltet sich ab, und *Batterie bei Verbindungsverlust aufwecken* startet sie mit dem
20-Sekunden-Impuls samt WLAN neu.

**Batterie-Steuerung**

| Feld | Entität | Wirkung |
|---|---|---|
| Schalter Netzladen | smarte Steckdose vor dem AC-Eingang der Delta/River | Netzladen ein/aus |
| Ladeleistung Netzladen | *AC Charging Power* der Delta/River | Ladeleistung beim Netzladen |
| Entladeleistung | *Custom Load Power* des PowerStream | Abgabe ins Haus |
| Art der Entladeleistung | *Stromzähler folgen (Nulleinspeisung)* | Abgabe folgt dem Verbrauch |
| Modus-Auswahl | *Power supply mode* des PowerStream | Speichern oder Abgeben |
| Mindestabstand zwischen Änderungen | 30 s | schont die EcoFlow-Cloud |

> **Tipp:** In der EcoFlow-App beim PowerStream die Verknüpfung mit einem Smartmeter aufheben. Sonst
> regelt der PowerStream die Abgabe selbst nach dem Zähler und überschreibt die Leistung, die die
> Integration setzt.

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
| Netzleistung | Leistung am Hauptzähler (z. B. Shelly 3EM) |
| Wechselrichter-Ausgangsleistung | *Inverter Output Watts* des PowerStream oder eine Mess-Steckdose am PowerStream – der Sensor sollte schon länger Werte liefern (siehe *Diagnose → Verlauf für das Lernen*) |
| AC-Ladeleistung der Batterie | Leistung der Steckdose vor dem AC-Eingang der Delta/River |
| Aus dem Netz geladene Energie | Energiezähler derselben Steckdose |
| Batterie geladene / entladene Energie | *Cumulative Energy Charge* / *Discharge* der Delta/River |
| PV-Erzeugung | *Solar 1 Watts* + *Solar 2 Watts* des PowerStream |
| PV-Prognose | Forecast.Solar-Eintrag der Balkonmodule |

### Hybrid-Wechselrichter mit Batterie

| Feld | typische Entität |
|---|---|
| Ladestand | Batterie-SoC des Wechselrichters |
| Schalter Netzladen bzw. Ladeleistung | „Grid charge“-Schalter bzw. Ladeleistungs-Zahl |
| Entladeleistung | Entlade- oder Einspeiselimit |
| Modus-Auswahl | Betriebsmodus (z. B. „Self use“, „Force charge“, „Backup“) |
| Batterieleistung (Hybrid-Wechselrichter) *(Messung & Prognose, Erweitert)* | Lade-/Entladeleistung der Batterie (z. B. Sungrow „Battery power“) |
| Wechselrichter-Ausgangsleistung | nur die PV-Leistung der Wechselrichter, ohne Batterie |
| PV-Erzeugung | dieselbe PV-Leistung (bzw. DC-Leistung der Module) |

Bei Hybrid-Wechselrichtern steckt die Batterie nicht in einer eigenen Mess-Steckdose. Damit
Hausverbrauch, Karte „Energiefluss“, Ladestand-Schätzung und Bilanz das Laden und Entladen sehen, die
**Batterieleistung** eintragen – positiv beim Entladen. Zählt dein Sensor beim Laden positiv, zusätzlich
**Batterieleistung negativ beim Entladen** einschalten. Weitere Wechselrichter (auch
Mikrowechselrichter) gehören mit in *Wechselrichter-Ausgangsleistung* und *PV-Erzeugung*.

Zuordnung der Modus-Optionen: *Aus Netz laden* → Zwangsladen bzw. Netzladen, *Entladen* →
Eigenverbrauch, *Halten* → Backup/Speichern – oder Eigenverbrauch, wenn eine Entladeleistung
gesteuert wird. Für reine Börsenpreise (Nord Pool) im Bereich *Strompreis* Zusatzkosten und MwSt.
eintragen.

### Nur Empfehlungen, eigene Automationen

Bereich *Batterie-Steuerung* leer lassen, Modus **„Nur empfehlen“** wählen und die Binärsensoren
**„Aus Netz laden“** und **„Entladen erlaubt“** in eigenen Automationen verwenden. Beispiel: Eine
Automation schaltet die Steckdose vor dem Ladegerät ein, solange „Aus Netz laden“ an ist.

---

## Im Betrieb

### Wie prüfe ich, ob alles richtig läuft?

1. **Diagnose öffnen:** *Batterieplaner → Diagnose* prüft Sensoren, ihren Verlauf, den gelernten
   Verbrauch, Wirkungsgrad und PV-Prognose und erklärt den aktuellen Plan – jeweils mit einem Hinweis,
   was du ändern kannst.
1. **Karte ansehen:** Sind Preise, PV-Prognose und Ladestand zu sehen? Liegen die geplanten Ladezeiten
   (blau) in günstigen Stunden?
2. **Sensor „Aktion“ öffnen:** Das Attribut `status` sollte `ok` zeigen. Andere Werte erklärt
   [Meine Batterie verliert regelmäßig die Verbindung](#meine-batterie-verliert-regelmäßig-die-verbindung)
   und [„Noch kein Plan vorhanden“](#die-karte-zeigt-noch-kein-plan-vorhanden).
3. *Batterieplaner → Diagnose →* **Gelernter Verbrauch** mit deinem üblichen Tagesverbrauch vergleichen.
4. **Steuerung testen:** Modus kurz auf **„Jetzt laden“** stellen – die Batterie sollte aus dem Netz
   laden. Danach zurück auf „Automatisch“ oder „Nur empfehlen“.

> **Tipp:** Neue Einstellungen zuerst einen Tag im Modus **„Nur empfehlen“** beobachten, dann auf
> **„Automatisch“** stellen.

### Wo finde ich die Diagnose-Datei?

*Batterieplaner → Diagnose →* ganz unten **Diagnose-Datei herunterladen**. Alternativ: *Einstellungen →
Geräte & Dienste → Smart Battery Planner →* drei Punkte beim Eintrag *→ Diagnose herunterladen*.

Sie enthält deine Einstellungen, den aktuellen Plan, die gelernten Werte, die Bilanz und die gemessene
Energie je Leistungssensor der letzten 10 Tage. Tibber-Zuhause sowie Anwesenheits- und Rückkehr-Helfer sind
geschwärzt. Die Namen deiner Sensoren und dein typischer Verbrauch je Stunde stehen darin.

> **Tipp:** Schick die Datei im Forum als private Nachricht.

### Die Bilanz passt nicht zur angezeigten Ersparnis

Prüfe diese drei Punkte:

1. **Hybrid-Wechselrichter:** Steht unter *Batterieplaner → Diagnose → Sensoren* eine Warnung? Laden oder
   Entladen wird dann doppelt gezählt, oder PV-Leistung fehlt in einem der Felder. Die richtige Belegung
   zeigt [Hybrid-Wechselrichter mit Batterie](#hybrid-wechselrichter-mit-batterie).
2. **Mindest-Preisvorteil:** Die Bilanz rechnet ihn als Verschleiß auf jede entladene kWh an, die Ersparnis
   auf den Kacheln nicht.
3. **Ladestand:** Ist die Batterie jetzt leerer als zu Beginn, zählt die Bilanz diese Energie als Kosten.

### Wann und wie oft wird geplant?

Alle 5 Minuten, zu jedem Viertelstundenwechsel und sofort, wenn der Ladestand nach einem Aussetzer
wieder vorliegt. Neue Preise (bei Tibber meist ab ca. 13 Uhr für den Folgetag) fließen automatisch ein.

### Was bedeutet der „Lade-Schwellenpreis“?

Bis zu diesem Strompreis lohnt es sich **gerade jetzt**, eine zusätzliche kWh in die Batterie zu
laden. Er ergibt sich aus dem Plan: was eine weitere kWh in der Batterie später an teurem Netzstrom
ersetzt, abzüglich Verlusten und Mindest-Preisvorteil. Er ändert sich mit Ladestand, Preisen und
PV-Prognose.

### Warum lädt die Batterie heute Nacht nicht aus dem Netz?

Die Antwort steht unter **Batterieplaner → Diagnose → „Laden aus dem Netz – warum (nicht)?“** – mit
den Zahlen des aktuellen Plans. Die häufigsten Gründe:

- **Der Preisunterschied ist zu klein.** Eine kWh aus der Batterie kostet
  `günstigster Preis ÷ Wirkungsgrad + Mindest-Preisvorteil` – bei 37 ct, 85 % und 3 ct also rund
  47 ct.
  Sind die teuren Stunden nicht teurer, spart Laden nichts.
- **Die Batterie reicht schon.** Was in den teuren Stunden gebraucht wird, ist bereits gespeichert
  oder kommt von der PV-Anlage.
- **Der gelernte Verbrauch ist zu niedrig.** Fehlt im Verlauf die Ausgangsleistung des
  Wechselrichters, sieht es so aus, als bräuchte das Haus abends nichts, während die Batterie es
  versorgt. Die Diagnose zeigt das unter *Gelernter Verbrauch* und *Verlauf für das Lernen*; siehe
  [Die Verbrauchsprognose wirkt unpassend](#die-verbrauchsprognose-wirkt-unpassend).

> **Tipp:** Willst du unabhängig von der Rechnung einmal voll laden, stelle den Modus auf
> **„Einmal günstig voll laden“** – siehe [Wie lade ich mehr, als der Plan berechnet?](#wie-lade-ich-mehr-als-der-plan-berechnet).

### Warum lädt die Batterie nicht, obwohl der Preis unter dem Lade-Schwellenpreis liegt?

Der Schwellenpreis sagt, dass sich die *nächste* kWh lohnt – der Plan wählt aber den *günstigsten*
Zeitpunkt. Liegen später noch günstigere Abschnitte, wird dort geladen. Den geplanten Zeitpunkt
zeigen der Sensor „Nächstes Netzladen“ und die Karte.

### Anwesenheit und Urlaub

Im Urlaub braucht das Haus nur die Grundlast (Kühlschrank, Router, Standby). Damit die Batterie dann
nicht für den gewohnten Verbrauch aus dem Netz lädt, kann die Integration eine **lange Abwesenheit**
berücksichtigen: Sie plant dann mit der *Grundlast* statt mit dem gelernten Verbrauch und lässt diese
Zeit beim Lernen weg – nach dem Urlaub stimmt die Prognose sofort wieder. **Kurze Abwesenheiten**
(Einkaufen, Arbeit) ändern nichts: In dieser Zeit läuft oft die Waschmaschine.

Einrichten unter *Konfigurieren → Messung & Prognose* (bzw. in der Seitenleiste unter *Einstellungen →
Stromzähler & Verbrauch*):

| Feld | Was eintragen |
|---|---|
| **Anwesenheit** | Eine Entität, die die Abwesenheit anzeigt – siehe unten. |
| **Zustände für lange Abwesenheit** *(Erweitert)* | Bei einem Helfer mit eigenen Zuständen: der Zustand der langen Abwesenheit, z. B. `lange Abwesenheit` – die Zustände des Helfers stehen zur Auswahl, sobald die *Anwesenheit* gespeichert ist. Dann gilt er sofort. |
| **Mindestdauer der Abwesenheit** *(Erweitert)* | Ohne eigene Zustände: so lange muss niemand zu Hause sein, Standard 24 h. |
| **Rückkehr** *(Erweitert, optional)* | Ein Datum/Uhrzeit-Helfer mit dem Zeitpunkt der Rückkehr (siehe unten). |

Geeignete Entitäten für **Anwesenheit**:

- **Ein Helfer „Präsenzstatus“** (Auswahl) mit Zuständen wie *Anwesend*, *kurze Abwesenheit*, *lange
  Abwesenheit*, den deine Automationen setzen – im Feld *Zustände für lange Abwesenheit* wählst du dann
  `lange Abwesenheit` aus.
- **Eine Personengruppe** oder einzelne **Person**: abwesend, wenn niemand zu Hause ist – zusammen mit der
  *Mindestdauer*.
- **Die Zone Home** (`zone.home`): abwesend, wenn 0 Personen zu Hause sind.
- **Ein Schalter „Urlaub“** (`input_boolean`): abwesend, solange er an ist.
- **Ein Präsenzmelder** (`binary_sensor` mit Geräteklasse *Anwesenheit* oder *Belegung*): abwesend bei „aus“.

Während einer langen Abwesenheit steht in der *Diagnose*, bis wann mit der Grundlast geplant wird; die
Kachel *Aktion* und die Karte *Energiefluss* zeigen „lange Abwesenheit“.

#### Rückkehr-Helfer anlegen

Ohne Rückkehr-Helfer nimmt die Integration an, dass die Abwesenheit über den ganzen Plan anhält – bis
sich die Anwesenheit ändert. Mit einem Helfer plant sie bis zur Rückkehr mit der Grundlast und danach
wieder mit dem gewohnten Verbrauch. So wird die Batterie rechtzeitig und günstig vor deiner Rückkehr
geladen.

1. *Einstellungen → Geräte & Dienste → Helfer → Helfer erstellen → Datum und/oder Uhrzeit*.
2. Name z. B. **Rückkehr**, Auswahl **Datum und Uhrzeit**, *Erstellen*.
3. In der Integration unter *Rückkehr* den neuen Helfer `input_datetime.ruckkehr` auswählen.
4. Vor dem Urlaub Datum und Uhrzeit der Rückkehr einstellen – z. B. als Kachel im Dashboard oder per
   Sprachassistent.

Ein Zeitpunkt in der Vergangenheit zählt nicht. Den Helfer musst du nach dem Urlaub also nicht
zurücksetzen. Es geht auch ein Sensor mit Zeitstempel, z. B. das Ende eines Urlaubs-Termins aus
deinem Kalender.

### Wie lade ich mehr, als der Plan berechnet?

Der Plan lädt genau so viel, wie sich nach Verlusten lohnt. Mehr Reserve bekommst du unter
*Konfigurieren → Strategie*:

| Einstellung | Wirkung |
|---|---|
| **Zuschlag auf den Verbrauch** | Der Plan rechnet z. B. mit 10 % mehr Verbrauch und lädt entsprechend mehr. |
| **Regelmäßig voll laden** | Alle z. B. 14 Tage einmal voll laden, damit die Ladestandsanzeige stimmt (wichtig bei LFP-Batterien wie EcoFlow). |
| **Voll laden, wenn günstig → Wenn laden, dann voll** | Wird ohnehin aus dem Netz geladen, dann bis zum maximalen Ladestand. |
| **Voll laden, wenn günstig → Günstigste Stunden des Tages** | In den günstigsten Stunden jedes Tages voll laden – unabhängig vom absoluten Preis. |
| **Voll laden, wenn günstig → Deutlich unter Durchschnitt** | Voll laden, wenn der Preis deutlich unter dem Durchschnitt der nächsten 24 Stunden liegt. |
| **Immer laden unter** | Voll laden bei Preisen bis zu einer festen Schwelle. |
| **Mindest-Preisvorteil** (Erweitert) | Kleiner Wert = Laden lohnt sich schon bei kleineren Preisunterschieden. |
| **Modus „Einmal günstig voll laden“** | Einmalig: lädt im günstigsten Zeitfenster der nächsten 24 Stunden voll und schaltet danach zurück auf *Automatisch* – z. B. vor einem Tag, an dem du viel Strom brauchst. |

> **Tipp:** Die Regeln laden immer in den günstigsten Abschnitten der jeweiligen Phase. Auf der
> Karte siehst du sofort, wann und bis zu welchem Ladestand geladen wird.

### Wie genau ist meine PV-Prognose?

Das zeigt die Kachel **PV-Prognose** in der Seitenleiste (und der Sensor *PV-Prognose
Treffsicherheit*): wie viel Prozent der vorhergesagten Energie tatsächlich gemessen wurden. Die
Integration vergleicht dafür jeden Tag die Prognose mit der **PV-Erzeugung** und passt sie nach
7 Tagen mit Messwerten **je Tagesstunde** an – einzelne Wolkentage fallen dabei nicht ins Gewicht.
Ausschalten lässt sich das unter *PV & Prognose → Erweitert → PV-Prognose automatisch anpassen*.

Weicht die Prognose dauerhaft stark ab (unter 70 % oder über 130 %, im Schnitt mindestens 0,3 kWh am Tag),
meldet Home Assistant das unter *Reparaturen*. Die 0,3 kWh kannst du unter *PV & Prognose → Erweitert →
PV-Hinweis ab Abweichung pro Tag* ändern. Meist fehlt dann etwas in der Einrichtung:

- **Nicht alle Modulflächen ausgewählt:** Unter *PV-Prognose* lassen sich mehrere Einträge wählen, die
  addiert werden – z. B. je ein Forecast.Solar-Eintrag für Süd- und Westdach. Gibt es einen Eintrag für
  die ganze Anlage, genügt dieser.
- **Ausrichtung, Neigung oder Leistung** stimmen in der Prognose-Integration nicht.
- **PV-Erzeugung unvollständig:** Bei mehreren Eingängen (z. B. *Solar 1* und *Solar 2*) alle auswählen.

> **Tipp:** Der *Faktor PV-Prognose* bleibt für feste Anteile gedacht, z. B. 0,5, wenn nur die Hälfte
> der Anlage diese Batterie lädt. Den Rest gleicht die automatische Anpassung aus.

### Was zeigt die rechte Achse der Karte (kW)?

Die Leistung von **PV-Prognose**, **PV (Ist)** und **Verbrauch**. Sie skaliert sich auf deren Höchstwert.
Die Batterie erscheint als **Ladestand in %** (lila Linie); 100 % entsprechen der eingetragenen
nutzbaren Kapazität.

### Wie passe ich die Karte an?

Im Dashboard die Karte bearbeiten. Unter **„Anzeige“** blendest du einzelne Elemente ein oder aus
(z. B. die Aktion „Entladen“, die PV-Prognose oder die Kennzahlen), unter **„Farben“** wählst du die
Farbe jedes Elements. Ausgeblendete Aktionen erscheinen als normale Preisfläche. Alle Optionen
gehen auch per YAML, siehe [README](README.md#dashboard-karte).

Zwei Ansichten sind zuschaltbar: eine eigene **Achse für den Ladestand (%)** und die **Kosten der
gespeicherten Energie**.

### Was zeigt die Linie „Kosten gespeicherte Energie“?

Was eine kWh kostet, die du aus der Batterie entnimmst – entlang des Plans. Netzladen bringt Energie
zum Preis beim Laden in die Batterie, PV-Strom zur Einspeisevergütung (Standard 0 ct), beim Entladen
wird anteilig entnommen. Dazu kommen die Lade- und Entladeverluste (der Wirkungsgrad) und der
Verschleiß (*Mindest-Preisvorteil*): Bei 34,6 ct Ladepreis, 85 % Wirkungsgrad und 1 ct Verschleiß kostet
eine entnommene kWh rund 41,7 ct. Die Linie sinkt also, wenn die Sonne nachlädt, und steigt beim
Netzladen. Liegt der Strompreis über der Linie, spart Entladen; liegt er darunter, nicht.
Ist die Batterie leer, endet die Linie. Für den heutigen Tag zeigt die Karte den aufgezeichneten Verlauf
des Sensors *Kosten gespeicherte Energie* (etwas blasser), ab jetzt die Planung.

### Wie sehe ich rückblickend, wann geladen, entladen oder eingespeist wurde?

In der Seitenleiste unter **Batterieplaner → Verlauf & Plan**. Jede Zeile ist ein Abschnitt mit
gleicher Aktion – mit Ladestand, geladener (Netz und PV) und entladener Energie, Ø Strompreis und
Ersparnis. Bei Lade-Abschnitten zeigt die Spalte *Ladeleistung* die mittlere Leistung – so fällt sofort
auf, wenn die Batterie langsamer lädt als eingestellt; mit *Ladeleistung zeigen* blendest du sie aus. Unter der Linie *Jetzt* folgt der Plan: geplante Zeilen mit Uhr-Symbol und dem Grund, warum
die Batterie dann lädt, hält oder entlädt. Mit *Vergangenheit* und *Planung* blendest du einen Teil
aus, *Morgen* zeigt nur den Plan für morgen.

Angelegte Haushaltsgeräte haben eigene Zeilen mit Startzeit, Programm und Verbrauch. Startet ein Gerät
erst nach Mitternacht, wähle *Nächste 2 Tage*. Laufendes und geplantes Laden des Autos steht ebenfalls dort,
wenn eine [Wallbox](#lohnt-es-sich-wärmepumpe-oder-wallbox-einzutragen) eingetragen ist. Der Filter *Geräte* blendet die Zeilen ein und aus.

> **Tipp:** Mit *Nur mit Energiefluss* und einem Klick auf *Aus PV geladen* siehst du sofort, wann die
> Sonne am meisten in die Batterie gebracht hat. Für längere Zeiträume als 10 Tage in den Einstellungen
> von Home Assistant die Aufbewahrung des Verlaufs (`recorder: purge_keep_days`) erhöhen.

### Wie wird die Ersparnis berechnet?

Jede geladene kWh merkt sich, was sie gekostet hat: Netzstrom den Preis beim Laden, PV-Strom die
Einspeisevergütung (Standard 0 ct). Als PV-Strom zählt nur der Überschuss, den du sonst eingespeist
hättest: Bezieht das Haus beim Laden Strom aus dem Netz, kostet dieser Teil den aktuellen Strompreis. Mit einem
Energiezähler für das Netzladen zählt stattdessen dessen Wert. Gibt die Batterie Energie ab, muss das Haus diese nicht zum
aktuellen Preis kaufen. Die Ersparnis ist der Unterschied – inklusive der Speicherverluste. Sie wird
getrennt nach *günstigem Laden* und *PV* ausgewiesen.

### Wie viel bringt die Planung wirklich?

Das zeigt der Reiter **Bilanz** in der Seitenleiste. Oben stehen deine Stromkosten in vier Varianten,
gemessen am Stromzähler und mit denselben Preisen gerechnet:

- **Ohne Batterie:** was du gezahlt hättest, wenn das Haus allen Strom aus Netz und PV direkt nimmt.
- **Batterie ohne Planung:** eine Batterie, die nur Sonnenstrom-Überschuss speichert und das Haus
  versorgt, sobald sie kann – so arbeiten die meisten Batterien ab Werk.
- **Feste Regel:** eine typische Preis-Automation. In den günstigsten 10 % jedes Tages lädt sie aus
  dem Netz – so weit, wie der Sonnenstrom der nächsten 24 Stunden die Batterie nicht füllt –, in den
  günstigsten 30 % entlädt sie nicht, sonst arbeitet sie wie die Batterie ohne Planung. Für den
  Sonnenstrom nimmt sie die tatsächliche Erzeugung, also eine perfekte Prognose.
- **Mit Planung:** was tatsächlich passiert ist.

Der Unterschied zur Batterie ohne Planung ist der **Vorteil der Planung**; darunter steht, wie die
Planung gegenüber der festen Regel abschneidet. Im Winter kommt er fast
nur vom günstigen Laden aus dem Netz, im Sommer auch davon, Sonnenstrom für die teuren Abendstunden
aufzuheben. Die ersten drei Varianten sind nachgerechnet, nicht gemessen: Grundlage sind dein
gemessener Verbrauch, die PV-Erzeugung und die Leistung an den Mess-Steckdosen. Dafür braucht die
Integration die *AC-Ladeleistung der Batterie* und die *Wechselrichter-Ausgangsleistung*.
Stand ein Messwert eine Stunde oder länger still – etwa weil ein Gerät oder das WLAN ausgefallen war
und Home Assistant den letzten Wert behalten hat –, bleibt diese Zeit in der Bilanz außen vor. Genauso
Stunden, in denen deine Batterie gar nicht erreichbar war (ihr Ladestand-Sensor meldet nichts): Dort
hätten auch die nachgerechneten Batterien nichts tun können. Unter dem Ergebnis steht, wie viele Stunden
verglichen wurden und warum welche fehlen. Und jede kWh, die eine Batterie abgibt, kostet in allen
Varianten den *Mindest-Preisvorteil* als Verschleiß – eine Variante, die viel mehr umsetzt, steht so
nicht besser da, als sie ist.

Abgeschlossene Monate rechnet die Integration nur einmal und merkt sie sich; beim Öffnen rechnet sie nur
den laufenden Monat neu. Ändert sich eine Einstellung, die die Bilanz beeinflusst (Sensoren, Grenzen der
Batterie, Mindest-Preisvorteil, Einspeisevergütung), rechnet sie alles neu. Wurden alte Werte in der
Langzeitstatistik korrigiert, setzt der Knopf **„Bilanz neu berechnen“** unter der Tabelle die
gespeicherten Monate zurück.

Darunter steht für jeden Monat, wie viel aus dem Netz und aus PV geladen, entladen und ins Netz
eingespeist wurde und wie viel die Batterie gespart hat. Die Werte kommen aus der Langzeitstatistik
von Home Assistant, reichen also bis zur Einrichtung der Integration zurück. Die Ersparnis in der
Tabelle ist dieselbe wie auf den Kacheln; die Bilanz oben rechnet über den Stromzähler und kann davon
um ein paar Cent abweichen. Fehlen dort viele Stunden, wird der Unterschied größer, denn die Ersparnis in
der Tabelle zählt die ganze Zeit.

---

## Beispiel-Automationen

Die Beispiele nutzen die Namen einer Instanz namens „Smart Battery Planner“. Heißt deine anders, passe
den Teil `smart_battery_planner` an – die richtigen Namen findest du unter *Einstellungen → Geräte &
Dienste → Smart Battery Planner*. `notify.notify` ersetzt du durch dein Handy, z. B.
`notify.mobile_app_dein_handy`. Neue Automation anlegen, Menü ⋮ → **In YAML bearbeiten** und
einfügen.

### Nachricht, wenn aus dem Netz geladen wird

Meldet den Beginn des Netzladens mit Preis und Ziel-Ladestand.

```yaml
alias: Batterie lädt aus dem Netz
triggers:
  - trigger: state
    entity_id: binary_sensor.smart_battery_planner_aus_netz_laden
    to: "on"
actions:
  - action: notify.notify
    data:
      message: >-
        Die Batterie lädt jetzt aus dem Netz für
        {{ states('sensor.smart_battery_planner_aktueller_preis') }} €/kWh
        bis {{ states('sensor.smart_battery_planner_ziel_ladestand') }} %.
```

### Abends ankündigen, wann nachts geladen wird

Um 21 Uhr eine Nachricht, wenn in den nächsten zwölf Stunden geladen werden soll.

```yaml
alias: Netzladen ankündigen
triggers:
  - trigger: time
    at: "21:00:00"
conditions:
  - condition: template
    value_template: >-
      {% set t = states('sensor.smart_battery_planner_nachstes_netzladen') | as_datetime %}
      {{ t is not none and t < now() + timedelta(hours=12) }}
actions:
  - action: notify.notify
    data:
      message: >-
        Heute Nacht lädt die Batterie ab
        {{ as_local(states('sensor.smart_battery_planner_nachstes_netzladen') | as_datetime).strftime('%H:%M') }}
        Uhr bis {{ states('sensor.smart_battery_planner_ziel_ladestand') }} %.
```

### Steckdose vor dem Ladegerät schalten

Für Batterien ohne eigene Steuerung im Modus **„Nur empfehlen“**: Eine smarte Steckdose vor dem
Ladegerät folgt der Empfehlung.

```yaml
alias: Ladegerät nach Plan
triggers:
  - trigger: state
    entity_id: binary_sensor.smart_battery_planner_aus_netz_laden
actions:
  - action: >-
      switch.turn_{{ 'on' if is_state('binary_sensor.smart_battery_planner_aus_netz_laden', 'on') else 'off' }}
    target:
      entity_id: switch.ladegeraet
```

### Nachricht, wenn die Batterie keinen Ladestand mehr liefert

Meldet sich, wenn die Integration seit 30 Minuten ohne echten Ladestand plant – etwa weil die Batterie
leer ist und sich abgeschaltet hat oder die Cloud nicht erreichbar ist.

```yaml
alias: Batterie ohne Ladestand
triggers:
  - trigger: state
    entity_id: sensor.smart_battery_planner_ladestand_planung
    attribute: source
    to:
      - estimated
      - assumed
    for: "00:30:00"
actions:
  - action: notify.notify
    data:
      message: Die Batterie meldet seit 30 Minuten keinen Ladestand.
```

### Ersparnis des Tages melden

Kurz vor Mitternacht die Ersparnis des Tages.

```yaml
alias: Ersparnis des Tages
triggers:
  - trigger: time
    at: "23:55:00"
actions:
  - action: notify.notify
    data:
      message: >-
        Die Batterie hat heute
        {{ states('sensor.smart_battery_planner_ersparnis_heute') }} € gespart.
```

---

### Waschmaschine, Trockner oder Geschirrspüler zur günstigsten Zeit starten

1. **Gerät anlegen:** *Einstellungen → Geräte & Dienste → Smart Battery Planner → Gerät hinzufügen* und das
   Gerät seines Herstellers auswählen (Miele, Home Connect …), nicht die Mess-Steckdose. Dorthin führt auch
   der Knopf in der Seitenleiste unter **Batterieplaner → Geräte**; dort siehst du später den geplanten Start
   und die gelernten Werte.
2. **Blueprint importieren** und daraus eine Automation erstellen:

| Gerät | Blueprint |
|---|---|
| **Miele** (SmartStart bzw. Startvorwahl) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fmiele.yaml) |
| **Bosch, Siemens, Neff, Gaggenau** (Home Connect) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fhome_connect.yaml) |
| **Alle anderen** – du legst selbst fest, wie dein Gerät startet | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fxaxix%2Fsmart-battery-planner%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsmart_battery_planner%2Fany_appliance.yaml) |

**Miele:** *Status*, *Start* und den *Start-Knopf* deines Geräts auswählen. Danach stellst du am Gerät wie
gewohnt SmartStart mit dem spätesten Start ein und erlaubst den Fernstart. Sobald das Gerät auf den Start
wartet, sucht die Automation in diesem Zeitfenster die günstigste Zeit. Alle 30 Minuten rechnet sie neu, falls
sich Preise oder Sonne ändern, und sofort, wenn du das Zeitfenster am Gerät änderst. Fällt die Verbindung aus,
startet das Gerät von selbst zur eingestellten Zeit.

**Home Connect:** *Betriebszustand* auswählen und wann das Gerät spätestens fertig sein soll. Dann gibt es zwei
Wege, einzeln oder zusammen:

- **Mit einem Tastendruck:** Als *Auslöser* zum Beispiel einen Taster wählen. Eingeplant wird dein
  *Standardprogramm* (vorbelegt: Eco 50 °C); am Gerät musst du nichts auswählen.
- **Direkt am Gerät:** *Nach dem Einschalten einplanen* aktivieren, dazu *Ausgewähltes Programm* und
  *Einschalter*. Gerät einschalten, Programm auswählen und stehen lassen: Nach 5 Minuten wird es eingeplant.

Soll ein Programm sofort laufen, startest du es wie gewohnt am Gerät. Das Gerät bekommt die Startvorwahl sofort
und startet selbst, auch wenn Home Assistant dann gerade nicht läuft. Am Gerät muss der Fernstart erlaubt sein.

**Andere Geräte:** Unter *So startet mein Gerät* trägst du die Aktion ein, mit der es startet, zum Beispiel
einen Knopf oder Schalter. Gibst du den *Status* an, wiederholt die Automation den Start, falls sich nichts tut.

**Nach dem Waschen kommt der Trockner?** Lege beide Geräte an und wähle in der Seitenleiste unter
**Batterieplaner → Geräte** bei der Waschmaschine unter *Danach läuft* den Trockner. Dann wird so
gestartet, dass Waschen und Trocknen zusammen am günstigsten sind. An der Automation änderst du nichts, und den Trockner startest du wie gewohnt selbst.

Unter *Bei Problemen* kannst du dir eine Nachricht schicken lassen; der Text steht in `{{ problem }}`.
Automationen, die deine Geräte bisher gestartet haben, schaltest du aus – sonst starten beide.

> **Tipp:** Verbrauch und Dauer lernt die Integration mit jedem Lauf. Bei Miele ist der Sensor
> *Energieverbrauch* anfangs deaktiviert – schalte ihn beim Gerät ein, **bevor** du es anlegst. Meldet dein
> Gerät keinen Verbrauch (z. B. über Home Connect), wähle beim Anlegen unter *Energieverbrauch* den Zähler
> seiner Mess-Steckdose; sonst gilt der eingetragene Wert.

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
  umsetzt (siehe [Beispiel-Automationen](#beispiel-automationen)).
- **Lernen braucht Verlauf.** Verbrauch, PV-Abgleich und Wirkungsgrad stützen sich auf den Verlauf in
  Home Assistant. Neue Sensoren brauchen daher ein paar Tage. **Tipp:** *Batterieplaner → Diagnose*
  zeigt, wie viel Verlauf schon da ist.
- **Eine Instanz je Batterie.** Mehrere Batterien richtest du jeweils als eigenen Eintrag ein; sie
  teilen sich den Hauszähler (siehe
  [Ich habe mehrere Batterien an einem Zähler](#ich-habe-mehrere-batterien-an-einem-zähler)).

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
| **Batterie soll halten, gibt aber Strom ab** | Der Wechselrichter gibt mehr ab, als die PV erzeugt – meist hängt die Entladeleistung noch auf einem alten Wert, weil das Gerät offline war. |
| **Geräte-Integration nicht geladen** | Die Integration deiner Batterie oder deines Wechselrichters ist nach einem Neustart nicht hochgekommen (z. B. EcoFlow Cloud). *Beheben* lädt sie neu. |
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

- **(no_prices):** Die Preisquelle liefert gerade keine Preise – Preisintegration prüfen.
- **(soc_unavailable):** Kein aktueller Ladestand und keine Schätzung möglich – siehe
  [Meine Batterie verliert regelmäßig die Verbindung](#meine-batterie-verliert-regelmäßig-die-verbindung).

Kurze Aussetzer überbrückt die Integration mit dem letzten bekannten Ladestand; sobald der Sensor
wieder einen Wert liefert, wird sofort neu geplant. Die Karte nutzt den Sensor **„Aktion“** der
Integration – ist ein anderer Sensor desselben Geräts gewählt, findet sie ihn selbst.

### Meine Batterie verliert regelmäßig die Verbindung

Drei Bausteine sorgen dafür, dass die Planung weiterläuft:

1. **Zweiter Ladestand-Sensor** (Bereich *Batterie*, „Erweitert“), z. B. der Ladestand aus Sicht des
   Wechselrichters. Solange der erste Sensor in den letzten 30 Minuten gemeldet hat, gilt er; sonst
   der zuletzt gemeldete Wert – ein Cloud-Gerät, das nach einem Verbindungsabbruch seinen alten Wert
   stehen lässt, fällt so auf. Ein Wert von 0 vom
   zweiten Sensor gilt als „offline“.
2. **Ladestand bei Ausfällen schätzen** (Bereich *Batterie*, „Erweitert“): Fehlt jeder aktuelle Wert,
   rechnet die Integration den Ladestand bis zu 12 Stunden aus den gemessenen Leistungen weiter –
   AC-Ladeleistung der Batterie, Wechselrichter-Ausgang und PV-Erzeugung (Bereich *Messung &
   Prognose*). Lokal messende Sensoren wie smarte Steckdosen eignen sich dafür besonders. Sobald wieder
   ein echter Wert kommt, wird abgeglichen und sofort neu geplant.
3. **Veraltete Werte erkennen:** Wurde ein Wert länger als 30 Minuten nicht gemeldet und zeigt die
   Energiebilanz inzwischen eine deutliche Änderung, nutzt die Integration die Schätzung.
4. **Kein Wert:** Fehlt jeder Ladestand (etwa nach einem Neustart, während eine leere Batterie offline
   ist), plant die Integration, als wäre die Batterie leer. Geladen wird also weiter, wenn es sich
   lohnt – viele Geräte, die sich bei 0 % abschalten, melden sich dadurch wieder.

> **Tipp für Batterien, die sich bei 0 % abschalten** (z. B. EcoFlow Delta): Schalte in der
> Seitenleiste unter *Einstellungen → Batterie → Erweitert* die Option **„Batterie bei Verbindungsverlust aufwecken“** ein. Hat die
> Integration keinen echten Ladestand – nach einem Neustart oder wenn nicht einmal die Schätzung
> reicht –, schaltet sie nach 10 Minuten für 20 Sekunden das Netzladen ein; die Batterie meldet sich
> dann meist wieder. Eigene Automationen dafür sind nicht mehr nötig. Den **minimalen Ladestand** in der
> Integration und in der App des Herstellers dafür auf **0 %** lassen: Bleibt die Batterie bei z. B. 5 %
> eingeschaltet, startet ihr WLAN nicht neu und die Verbindung kommt oft nicht zurück.

Der Sensor **„Ladestand (Planung)“** zeigt den Ladestand, mit dem die Integration gerade plant; sein
Attribut `source` nennt die Quelle: `sensor` (Ladestand-Sensor), `fallback` (zweiter Sensor),
`estimated` (geschätzt), `stale` (letzter Wert, kurz überbrückt) oder `assumed` (kein Wert, als leer
angenommen). Den gleichen Stand zeigt das Attribut `status` des Sensors „Aktion“ (`soc_fallback`,
`soc_estimated`, `soc_stale`, `soc_assumed`).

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

Beim Halten gibt die Batterie höchstens so viel ab, wie die PV gerade erzeugt – nachts nichts. Entlädt
sie trotzdem, regelt meist noch etwas anderes dieselbe Leistung:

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

Die **Ersparnis** braucht die **Energiezähler „geladen“ und „entladen“** der Batterie (Bereich
*Messung & Prognose*) – Sensoren in kWh, die nur ansteigen. Sie zählt, sobald die Batterie nach der
Einrichtung Energie abgibt.

Den **Wirkungsgrad** misst die Integration bevorzugt an deinen **Mess-Steckdosen**: Sind
*AC-Ladeleistung der Batterie* (Steckdose vor dem Ladegerät) und *Wechselrichter-Ausgangsleistung*
eingetragen, vergleicht sie, was aus dem Netz hineingeht und was am Wechselrichter wieder herauskommt –
abzüglich der PV-Erzeugung. Das ist genauer als die Zähler der Batterie, die Verluste im Ladegerät oft
nicht mitzählen. Ohne Steckdosen nutzt sie die Energiezähler der Batterie.

- Ein Messwert entsteht, wenn die Batterie einen Ladestand erneut erreicht und dazwischen mindestens die
  halbe nutzbare Kapazität geladen und entladen hat – meist nach ein bis zwei vollen Zyklen.
- Durchläufe mit nennenswerter Sonne (mehr als ein Zehntel der geladenen Energie) werden übersprungen,
  weil sich PV- und Batteriestrom am Wechselrichter nicht sauber trennen lassen. Im Winter geht es daher
  meist schneller als im Sommer.
- Den Stand siehst du in der Seitenleiste auf der Kachel *Gemessener Wirkungsgrad*. Vor der ersten
  Messung steht dort „wird gemessen“ und z. B. „erste Messung zu 60 % fertig“. Nach der ersten Messung
  steht dort ihr Wert mit „vorläufig (1 von 3 Messungen)“ – genutzt wird er ab der dritten – und wie weit
  die nächste ist.
  Bei 100 % fehlt nur noch, dass die Batterie wieder auf den Ladestand vom Beginn kommt.
- Bis zum dritten Messwert plant die Integration mit dem eingetragenen Wirkungsgrad, danach mit dem
  Median der letzten fünf Messungen.
- Einzelne Messungen können niedriger ausfallen, wenn die Batterie langsam über ein bis zwei Tage
  entlädt: Wechselrichter arbeiten bei kleiner Leistung ungünstiger. Der Median fängt solche Ausreißer ab.
- **Eigenverbrauch:** Batterie und Wechselrichter ziehen auch im Leerlauf ein paar Watt (bei EcoFlow
  Delta und PowerStream zusammen oft 10–20 W). Die Integration misst das getrennt – wie viel Ladestand
  die Batterie verliert, während sie weder lädt noch einspeist und keine Sonne scheint – und zeigt es in
  der *Diagnose* unter *Wirkungsgrad*. Der Eigenverbrauch zählt dann nicht mehr zum Wirkungsgrad,
  sondern wird als fester Verbrauch eingeplant. Für den ersten Wert braucht sie rund 12 Stunden
  Leerlauf, meist zwei bis drei Nächte. Messwerte des Wirkungsgrads von vorher enthalten den
  Eigenverbrauch noch; wer sie loswerden will, misst danach den Wirkungsgrad neu (Tipp unten).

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

### Ich habe mehrere Batterien an einem Zähler

Für jedes System eine eigene Instanz anlegen und den **Anteil am Hausverbrauch** aufteilen (z. B. je
50 %); Details in der [README](README.md#mehrere-batterien--systeme). Mehrere Wechselrichter oder
PV-Strings brauchen keine eigene Instanz: In *Wechselrichter-Ausgangsleistung*, *PV-Erzeugung*,
*AC-Ladeleistung* und *Batterieleistung* lassen sich mehrere Sensoren auswählen, sie werden addiert.
