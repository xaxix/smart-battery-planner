# Karten fürs Dashboard

[English](../en/cards.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Ein Dashboard ist eine Seite in Home Assistant, die du dir selbst zusammenstellst. Die Karten dafür sind mit der
Integration schon installiert:

1. Dashboard öffnen, oben rechts auf den Stift (*Bearbeiten*) und dann auf *Karte hinzufügen* klicken.
2. Nach „Smart Battery Planner“ suchen und die gewünschte Karte wählen.
3. Den Sensor **„Aktion“** des Batterieplaners auswählen und speichern.

Alles lässt sich im Fenster der Karte anklicken. Die Textblöcke (YAML) auf dieser Seite brauchst du nur, wenn du Karten
lieber als Text bearbeitest. Bei mehreren Batterien legst du eine Karte pro Batterie an.

**Inhalt:** [Batterieplan](#karte-batterieplan) · [Günstige Zeiten](#karte-günstige-zeiten) · [Geplante
Geräte](#karte-geplante-geräte) · [Energiefluss](#karte-energiefluss) · [Weitere
Elemente](#weitere-dashboard-elemente)

## Karte „Batterieplan“

<p align="center"><img src="../../assets/card-preview.png" alt="Karte Batterieplan" width="720"></p>

- **Strompreise** als Flächen vom heutigen Tag bis zum Ende der bekannten Preise. Vergangene Preise sind blass; in
  der Zukunft zeigt die Farbe die **geplante Aktion**.
- **PV (Solarstrom):** die Vorhersage als orange Kurve, was heute wirklich erzeugt wurde als grüne Fläche.
- **Ladestand:** heutiger Verlauf durchgezogen, Plan gestrichelt. Der Verlauf zeigt den Ladestand, mit dem die
  Integration plant – auch wenn die Batterie zwischendurch keine Verbindung hat.
- **Kennzahlen:** aktuelle Aktion, nächstes Netzladen mit Ziel-Ladestand, durchschnittlicher
  Ladepreis.
- **Zuschaltbar:** eine eigene Achse für den Ladestand in % und die [Kosten der gespeicherten
  Energie](#kosten-der-gespeicherten-energie) als Linie.
- Antippen oder Überfahren zeigt die Details je Viertelstunde; fehlt ein Ladestand-Wert, steht dort „Wert fehlt“.

**Anpassen:** Im Karteneditor legst du unter **„Anzeige“** fest, welche Elemente erscheinen, und unter
**„Farben“** die Farbe jedes Elements. Ausgeblendete Aktionen erscheinen als normale Preisfläche. Ohne Änderung
bleibt alles wie oben gezeigt. Für **E-Ink-Displays** gibt es *Schwarz-Weiß*: Die Aktionen erscheinen dann als
Muster (Laden schwarz, Entladen schraffiert, Einspeisen gepunktet), die Linien unterscheiden sich durch ihr
Strichmuster. Dieselben Optionen gehen auch per YAML:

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

### Was zeigt die rechte Achse (kW)?

Wie viel Strom die Solarmodule liefern (**PV-Prognose** und **PV (Ist)**) und wie viel das Haus braucht (**Verbrauch**).
Die lila Linie ist der **Ladestand** der Batterie: ganz unten leer, ganz oben 100 %. Sie hat auf Wunsch eine eigene Achse.

### Kosten der gespeicherten Energie

Die Linie zeigt, was eine kWh kostet, die du aus der Batterie nimmst. **Liegt der Strompreis über der Linie, spart
Entladen Geld. Liegt er darunter, nicht.**

- **Strom aus dem Netz** kostet, was du beim Laden bezahlt hast. **Solarstrom** kostet, was du fürs Einspeisen bekommen
  hättest (ohne Vergütung 0 ct).
- Dazu kommen die Speicherverluste und die Abnutzung der Batterie (*Mindest-Preisvorteil*).

Ein Beispiel: Du lädst für 34,6 ct. Nur 85 % kommen wieder heraus, also kostet eine entnommene kWh 34,6 ÷ 0,85 = 40,7 ct.
Mit 1 ct Abnutzung sind es 41,7 ct.

Lädt die Sonne nach, sinkt die Linie. Ist die Batterie leer, endet sie. Der blassere Teil ist der bisherige Tag, ab jetzt
folgt der Plan.

## Karte „Günstige Zeiten“

Für die Frage „Wasche ich jetzt oder warte ich besser?“: *Karte hinzufügen →* „Günstige Zeiten (Smart Battery
Planner)“ und wieder den Sensor **„Aktion“** wählen.

<p align="center"><img src="../../assets/price-card-preview.png" alt="Karte Günstige Zeiten: Strompreis jetzt 25,2 ct (mittel), Empfehlung Besser warten ab 12:00 mit Sonnenstrom, farbiges Preisband mit den drei besten Zeitfenstern, Auswahl 1 h, 2 h, 3 h und die Liste der günstigsten Zeiten" width="420"></p>

- **Preis jetzt** mit Einordnung *günstig*, *mittel* oder *teuer* im Vergleich zu den nächsten 24 Stunden.
- **Empfehlung:** *Jetzt ist ein guter Zeitpunkt* – oder *Besser warten* mit Startzeit, Preis und ungefährer
  Ersparnis.
- **Preisband** von jetzt bis zum Ende der bekannten Preise (grün = günstig, rot = teuer) mit den besten
  Zeitfenstern.
- **Laufzeit wählen** (z. B. 1 h, 2 h, 3 h) – die Karte sucht Zeitfenster, die für die ganze Laufzeit günstig
  sind, nicht nur für eine Viertelstunde. Bei fast gleichem Preis kommt das frühere Fenster zuerst: Wegen 0,2 ct
  wartet niemand bis morgen. Die Karte merkt sich die zuletzt gewählte Laufzeit. Mit *Vorausgewählte Laufzeit*
  startet sie stattdessen immer mit derselben, praktisch für Wandtablets und E-Ink-Displays.
- **☀ Sonnenstrom:** Hier bleibt laut Plan Solarstrom übrig, den die Batterie nicht mehr aufnehmen kann – ideal zum Waschen.
  Er kostet dich nur die Einspeisevergütung, die dir entgeht. Solarstrom, der sonst in die Batterie ginge, zählt zum
  normalen Preis, denn er fehlt dir später.
- **🔋** markiert Zeiten, in denen die Batterie selbst aus dem Netz lädt – dort ist Strom ohnehin günstig.
- **Schwarz-Weiß für E-Ink-Displays:** Mit der Option *Schwarz-Weiß* kommt die Karte ohne Farben und Grautöne aus.
  Das Preisband zeigt günstig weiß, mittel schraffiert und teuer schwarz, statt 🔋 steht ↯.
- **Anpassen für Wand- und E-Ink-Displays:** *Schriftgröße* und *Größe des aktuellen Preises* in Prozent machen
  die Karte aus der Entfernung lesbar. Ohne Touch blendest du die Laufzeit-Knöpfe aus und legst die Laufzeit über
  *Vorausgewählte Laufzeit* fest. Zeitstrahl und Symbol-Erklärung lassen sich ebenfalls ausblenden.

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

## Karte „Geplante Geräte“

Wann startet die Spülmaschine, und wann lädt das Auto? *Karte hinzufügen →* „Geplante Geräte (Smart Battery Planner)“
und den Sensor **„Aktion“** wählen.

<p align="center"><img src="../../assets/devices-card-preview.png" alt="Karte Geplante Geräte: oben das farbige Preisband, darunter je Gerät eine Zeile mit Start, Ende, Verbrauch und Kosten; der Trockner läuft und zeigt seinen Fortschritt, der Geschirrspüler ist für morgen geplant, das Auto lädt" width="420"></p>

- **Eine Zeile je Gerät** mit Start und Ende, Programm, Verbrauch und ungefähren Kosten zum Strompreis dieser Zeit.
- **Gerät läuft:** Der grüne Balken zeigt, wie weit das Programm ist, zum Beispiel „läuft · 64 %“. Gerechnet wird vom
  Start bis zum voraussichtlichen Ende. Daneben steht die Restdauer.
- **Auto lädt:** Die Karte zeigt die Restdauer, das Ende und wie viel Strom noch fehlt. Der blaue Balken zeigt, wann
  geladen wird, auch mit Pausen dazwischen.
- **Gerät ist geplant:** Der blaue Balken zeigt, wann es läuft. Er liegt genau unter der passenden Uhrzeit in der
  Leiste *Strompreis*. In dieser Leiste heißt grün günstig und rot teuer. Ein schraffierter Balken ist noch nicht
  sicher: Der Trockner läuft zum Beispiel meistens nach der Waschmaschine, oder das Gerät startet spätestens zu dieser
  Zeit.
- **Geräte auswählen und sortieren:** Ohne Auswahl erscheint alles, was läuft oder geplant ist, nach Uhrzeit. Hakst du
  im Karteneditor Geräte an, stehen nur diese da, auch mit „nicht geplant“. Die Reihenfolge änderst du dort mit den
  Pfeilen.
- **Nur bei Bedarf anzeigen:** Schalte *Karte ausblenden, wenn nichts läuft oder geplant ist* ein. Hast du Geräte
  angehakt, zählen nur diese: Sind sie alle „nicht geplant“, verschwindet die Karte. Beim Bearbeiten des Dashboards
  bleibt sie sichtbar.

```yaml
type: custom:smart-battery-planner-devices-card
entity: sensor.smart_battery_planner_aktion   # Aktions-Sensor deiner Instanz
title: Geplante Geräte      # optional
devices:                    # optional: nur diese Geräte (Name), in dieser Reihenfolge
  - Geschirrspüler
monochrome: false           # Schwarz-Weiß für E-Ink-Displays
font_size: 100              # Schriftgröße in % (z. B. 140 für E-Ink-Displays)
hide_timeline: false        # Strompreis-Leiste und Balken ausblenden
hide_empty: false           # Karte ausblenden, wenn nichts läuft oder geplant ist
```

## Karte „Energiefluss“

Statt einzelner Anzeigen für Ladestand, Netzbezug und Strompreis zeigt diese Karte auf einen Blick, was gerade
passiert: *Karte hinzufügen →* „Energiefluss (Smart Battery Planner)“ und den Sensor **„Aktion“** wählen.

<p align="center"><img src="../../assets/flow-card-preview.png" alt="Karte Energiefluss: oben „Hält die Ladung“, vor hellem Himmel das Haus mit 180 W Verbrauch und einem Ring zu einem Drittel gelb und zwei Dritteln blau; PV liefert 390 W, davon 60 W ins Haus und 330 W auf einem Bogen direkt in die Batterie, das Netz 120 W ins Haus; darunter „Haus versorgt aus: PV 33 % · Netz 67 %“, Preis jetzt, Ladestand, Ersparnis heute, der nächste Schritt und das günstigste Zeitfenster für 2 Stunden" width="420"></p>

- **Oben**, was der Batterieplaner gerade macht – z. B. *Lädt aus dem Netz* oder *Versorgt das Haus*, dazu der
  Modus, wenn er nicht auf *Automatisch* steht.
- **In der Mitte** das Haus mit seinem Verbrauch, darum PV, Netz und Batterie als farbige Kreise mit Leistung und
  Zustand – z. B. „1,80 kW · Bezug“ oder „330 W · 52 % · lädt“. Leuchtende Punkte wandern in Flussrichtung, umso
  schneller, je mehr Strom fließt – auch auf direktem Weg, ohne Umweg über das Haus: PV oder Netz laden die
  Batterie, PV oder Batterie speisen ins Netz ein. An der Batterie steht, ob sie lädt, liefert oder *hält*
  (sie gibt nichts ab und spart ihren Strom für später auf).
- **Haus versorgt aus:** Der Ring um das Haus ist nach Herkunft eingefärbt; darunter steht, welcher Anteil des
  Verbrauchs gerade von PV, Batterie und Netz kommt.
- **Himmel im Hintergrund:** tagsüber hell, nachts dunkel mit Mond und Sternen (nach der Sonne in Home Assistant);
  abschaltbar.
- **Unten** Preis jetzt (günstig, mittel, teuer), Ladestand, Ersparnis heute, was als Nächstes geplant ist, und
  das **günstigste Zeitfenster** für ein Gerät – gerechnet wie in der Karte „Günstige Zeiten“, z. B. „Sa.,
  05:15–07:15 · rund 18,3 ct“ (Laufzeit einstellbar, Standard 2 h).

### Design wählen

Hast du die Karte schon, öffne ihren Editor: im Dashboard oben rechts auf den Stift, dann an der Karte auf *Bearbeiten*.
Unter **Design** wählst du, wie sie aussieht. Die Werte sind in jedem Design gleich.

![Die sechs Designs der Karte Energiefluss: Hausansicht als Haus und als Wohnung im Regen, Dunkel, Standard, Tablet, Schlicht und Liste](../../assets/flow-designs.png)

Der Text unter den Bildern (Herkunft des Stroms, Preis, nächster Schritt) ist hier weggelassen.

- **Standard:** wie oben beschrieben.
- **Tablet:** große Zahlen, zum Beispiel für ein Tablet an der Wand. Herkunft des Stroms, Preis, Ersparnis, nächster
  Schritt und günstigstes Zeitfenster entfallen. Geräte und erwarteter Solarstrom lassen sich trotzdem anzeigen.
- **Dunkel:** leuchtende Linien auf dunklem Grund.
- **Schlicht:** einfache Kacheln ohne Bewegung.
- **Liste:** Solarstrom, Batterie, Netz und Haus untereinander, auf dunklem Grund und ohne Bewegung.
- **Hausansicht:** ein fotorealistisches Bild, das mit Jahreszeit und Tageszeit von selbst wechselt.

Für die **Hausansicht** gibt es zwei weitere Felder:

- **Gebäude in der Hausansicht:** *Haus* oder *Wohnung mit Balkon*. Batterie, Wärmepumpe und Wallbox mit Auto stehen im
  Bild, sobald du sie im Batterieplaner angelegt hast. Das Auto ist auch zu sehen, wenn es gerade unterwegs ist. Die
  Wohnung zeigt Solarmodule und Batterie auf dem Balkon, aber keine Wärmepumpe und keine Wallbox.
- **Wetterdienst für die Hausansicht:** Wähle deinen Wetterdienst aus Home Assistant, dann zeigt das Bild das aktuelle
  Wetter. Ohne Auswahl ist der Himmel immer klar. Auf dem Winterbild liegt immer Schnee, unabhängig vom echten Wetter.

Hast du beim Bearbeiten der Karte *Schwarz-Weiß (für E-Ink-Displays)* eingeschaltet, siehst du immer das Design
*Standard*, egal was du unter *Design* wählst.

Du kannst auch ein [eigenes Design entwerfen](designs.md), ohne zu programmieren.

### Geräte einzeln anzeigen

Unter **Geräte** legst du fest, ob die Karte deine Wärmepumpe, Wallbox, weitere Großverbraucher (zum Beispiel einen
Heizstab) und Haushaltsgeräte zeigt. Sie müssen dafür in der Seitenleiste unter *Batterieplaner → Geräte* angelegt sein.

- **Nicht anzeigen:** So ist es zuerst eingestellt.
- **Einzeln, solange sie Strom brauchen** oder **Immer einzeln:** Jedes Gerät bekommt einen eigenen Kreis oder eine
  eigene Kachel.
- **Nur als Textzeile darunter:** Die Geräte stehen als Text unter dem Bild. Am Haus steht weiter der ganze Verbrauch.

Zeigt die Karte Wärmepumpe, Wallbox und weitere Großverbraucher einzeln, zieht sie deren Leistung vom Haus ab. Braucht
das Haus zum Beispiel 3 kW und die Wallbox davon 2 kW, steht am Haus 1 kW. Bei Haushaltsgeräten wie der Spülmaschine
steht nur, bis wann sie laufen. Ihr Verbrauch bleibt beim Haus. Waschmaschine, Trockner und Spülmaschine haben eigene
Symbole: Trommel mit Wasser, warme Luft, Glas mit Teller. Die Karte erkennt sie am Namen, zum Beispiel „Trockner Keller“,
oder an den Angaben des Geräts. Siehst du nur eine leere Trommel, ergänze das Wort über *Gerät ändern* im Feld *Name*.

Bei mehr als vier Geräten zeigt die Karte die drei mit dem höchsten Verbrauch und fasst die übrigen zusammen.

### Erwarteter Solarstrom

Mit **Erwarteten Solarstrom für heute und morgen anzeigen** steht unter dem Bild, wie viel Solarstrom für den ganzen
heutigen und den morgigen Tag vorhergesagt ist. Dafür brauchst du eine PV-Prognose, also eine Vorhersage für deinen
Solarstrom, zum Beispiel von Forecast.Solar. Du trägst sie in der Seitenleiste unter *Batterieplaner → Geräte →
PV-Anlage* im Feld *PV-Prognose* ein. Ohne sie bleibt die Zeile weg.

**Die Karte zeigt andere Werte als dein Vorhersagedienst?** Das ist meist gewollt. Die Karte zeigt die Werte, mit denen
der Batterieplaner plant. Er vergleicht die Vorhersage jeden Tag mit dem Strom, den deine Module wirklich erzeugt haben.
Nach etwa 7 Tagen hat er genug Messwerte und passt die Vorhersage ab dann laufend an. Wie weit beide auseinanderliegen,
steht unter *Batterieplaner → Diagnose*.

Ist der Wert viel zu niedrig oder viel zu hoch, prüfe unter *Batterieplaner → Geräte → PV-Anlage*:

- Sind bei *PV-Erzeugung* die Sensoren aller Module ausgewählt, für die die Vorhersage gilt? Fehlt einer, hält der
  Batterieplaner die Vorhersage für zu hoch und senkt sie zu stark.
- Sind bei *PV-Prognose* alle Vorhersagen für deine Module ausgewählt, zum Beispiel eine je Dachseite?
- Steht unter *Erweiterte Einstellungen* der *Faktor PV-Prognose* auf 1? Mit dieser Zahl wird die Vorhersage
  malgenommen. Ein anderer Wert ist nur richtig, wenn die Vorhersage auch für Module gilt, die nicht an dieser Batterie
  hängen: Gehört nur die Hälfte zur Batterie, trage 0,5 ein.

Hast du bei *PV-Erzeugung* oder *PV-Prognose* etwas geändert, beginnt der Vergleich von selbst neu. Bis wieder genug
Messwerte da sind, zeigt die Karte die Vorhersage ohne Anpassung.

### Was die Karte braucht

Die Karte liest die Leistungssensoren aus den Einstellungen der Integration (Netzleistung,
Wechselrichter-Ausgangsleistung, AC-Ladeleistung der Batterie, PV-Erzeugung) live – ohne eigene Einrichtung. Fehlt
ein Sensor, lässt sie den passenden Teil weg. Auch hier gibt es *Schwarz-Weiß* für E-Ink-Displays (Pfeile statt
Farben, ohne Bewegung und Hintergrund).

Das Feld *Schriftgröße der Texte über und unter dem Bild* ändert nur diese Texte. Die Zahlen und Texte im Bild gehören zur Grafik: Sie
werden größer, wenn die Karte breiter ist. Die Breite stellst du beim Bearbeiten der Karte im Reiter *Layout* ein. Brauchst
du große Zahlen, zum Beispiel an der Wand, wähle das Design *Tablet*.

Alles lässt sich im Karteneditor einstellen. Die folgenden Zeilen brauchst du nur, wenn du die Karte lieber als Text
(YAML) einrichtest:

```yaml
type: custom:smart-battery-planner-flow-card
entity: sensor.smart_battery_planner_aktion   # Aktions-Sensor deines Batterieplaners
title: Strom jetzt          # optional
design: standard            # standard, tablet, dark, simple, list, house (Hausansicht) oder Dateiname deines eigenen Designs ohne .json
building: house             # Hausansicht: house oder flat (Wohnung)
weather: weather.home       # Hausansicht: dein Wetterdienst, optional
show_devices: active        # active (solange sie Strom brauchen), always (immer) oder list (Textzeile)
show_pv_forecast: true      # erwarteten Solarstrom anzeigen
monochrome: false           # Schwarz-Weiß für E-Ink-Displays
font_size: 100              # Schriftgröße der Texte über und unter dem Bild in %
hide_background: false      # Himmel im Hintergrund ausblenden
hide_share: false           # Anteile „Haus versorgt aus“ ausblenden
window_hours: 2             # Laufzeit für das günstigste Zeitfenster in Stunden
hide_details: false         # Preis, Ladestand, nächsten Schritt und Zeitfenster ausblenden
```

## Weitere Dashboard-Elemente

Für Fortgeschrittene: Modus und Ersparnis pro Monat mit den Karten von Home Assistant. Beim Hinzufügen einer Karte ganz
unten *Manuell* wählen und den Text einfügen:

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
