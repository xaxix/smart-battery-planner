# Eigene Designs für die Karte „Energiefluss“

[English](../en/designs.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Die Karte „Energiefluss“ zeigt, woher dein Strom gerade kommt und wohin er fließt. Gefällt dir keines der
[fertigen Designs](cards.md#design-wählen), kannst du ein eigenes entwerfen und es, wenn du magst, für alle beisteuern.

Programmieren musst du nicht. Ein Design ist eine Textdatei, in der steht, was wo auf dem Bild zu sehen ist. Etwas Geduld
beim Ausprobieren hilft. Die Werte rechnet immer die Karte aus, du bestimmst nur das Aussehen.

![Beispiel „Meine Liste“: auf dunklem Grund untereinander Sonne, Batterie, Netz und Haus, jeweils mit Symbol links und Wert rechts](../../assets/design-example.png)

## So probierst du es aus

> **Hast du in der Testversion 2.2.0b2 schon ein eigenes Design gespeichert? Dann sichere es, bevor du aktualisierst.**
> Dort lag der Ordner noch in `custom_components` → `smart_battery_planner` → `frontend` → `designs`, und jedes Update
> leert ihn. Öffne deine Datei im *File editor*, kopiere den ganzen Text und speichere ihn auf deinem Computer. Nach dem
> Update und dem Neustart legst du die Datei mit Schritt 3 im neuen Ordner wieder an.

1. Kopiere das [Beispiel unten](#ein-ganzes-beispiel): Fahre mit der Maus darüber und klicke rechts auf das Symbol mit den
   zwei Blättern.
2. Öffne in Home Assistant einen Editor für Dateien, zum Beispiel *File editor*. Fehlt er dir, gehe auf *Einstellungen →
   Apps* (früher *Add-ons*), suche im Store nach *File editor*, installiere und starte ihn. Fehlt dir der Menüpunkt,
   brauchst du Zugriff auf den Ordner, in dem Home Assistant seine Dateien speichert. Frag die Person, die es eingerichtet
   hat, oder im [Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372).
3. Klicke im *File editor* oben links auf das Ordnersymbol und dann nacheinander auf `smart_battery_planner`
   und `designs`. Gemeint ist der Ordner gleich in der ersten Liste, nicht der gleichnamige in `custom_components`. Der
   Batterieplaner legt ihn ab Version 2.2.0b3 selbst an. Siehst du ihn nach dem Update nicht, starte Home Assistant neu.
   Erstelle dort eine neue Datei, zum Beispiel `meine-liste.json`. Der Name besteht aus kleinen Buchstaben ohne Umlaute,
   Ziffern und Bindestrichen und endet auf `.json`. Füge das Beispiel ein und speichere mit dem Diskettensymbol oben rechts.
4. Lade dein Dashboard im Browser neu. Klicke oben rechts auf den Stift, dann an der Karte „Energiefluss“ auf
   *Bearbeiten*. Unter **Design** steht jetzt *Meine Liste*.
5. Ändere etwas. Ersetze zum Beispiel in der Zeile `background` den Wert `#1f2937` durch `#14532d`, speichere und lade das
   Dashboard neu: Der Hintergrund ist jetzt dunkelgrün. Solche Farbcodes findest du im Internet unter
   „Color Picker“: Farbe anklicken und den Code mit dem `#` kopieren.

Deine Datei bleibt bei jedem Update des Batterieplaners erhalten und ist auch in den Backups von Home Assistant
enthalten, sofern du dort die Einstellungen mitsicherst. Heißt sie wie ein mitgeliefertes Design, zum Beispiel
`tablet.json`, zeigt die Karte deine Fassung.

### Wenn etwas nicht stimmt

Dann zeigt die Karte das Design *Standard* und darüber den Grund auf Englisch. In der Auswahl steht ein ⚠ vor dem Namen.
Die häufigsten Meldungen:

| Meldung | Was zu tun ist |
|---|---|
| `line 12: Expecting ',' delimiter` | In Zeile 12 oder am Ende der Zeile davor fehlt ein Komma |
| `element 3, x: has to be a number without quotation marks` | Beim dritten Eintrag unter `elements` steht hinter `x` eine Zahl in Anführungszeichen. Nimm sie weg. Als Eintrag zählt alles in geschweiften Klammern, leere Zeilen zählen nicht |
| `element 3, colour: is not known here` | Diese Angabe gibt es nicht, oft ist es ein Tippfehler |
| `element 3: lies outside the picture` | Der Eintrag ragt über den Rand hinaus. Ändere `x`, `y` oder die Größe |
| `the value grid.power is missing` | Ein [Wert, den jedes Design zeigen muss](#diese-werte-gibt-es), fehlt |

## Ein ganzes Beispiel

So entsteht das Bild von oben. Als *Liste* gehört dieses Design auch schon zur Karte. Die Zeile `author` brauchst du
nur, wenn du dein Design beisteuerst, sonst lösche sie:

```json
{
  "name": {"en": "My list", "de": "Meine Liste"},
  "author": "your-github-name",
  "width": 360,
  "height": 210,
  "background": "#1f2937",
  "colors": {"text": "#ffffff"},
  "devices": {"x": 12, "y": 214, "width": 336},
  "elements": [
    {"type": "icon", "icon": "pv", "x": 36, "y": 30, "color": "pv", "scale": 1.3},
    {"type": "text", "text": {"en": "Sun", "de": "Sonne"}, "x": 64, "y": 36, "size": 16, "align": "left", "show": "pv"},
    {"type": "value", "value": "pv.power", "x": 340, "y": 36, "size": 18, "align": "right", "weight": "bold"},

    {"type": "icon", "icon": "battery", "x": 36, "y": 80, "color": "battery", "scale": 1.3},
    {"type": "value", "value": "battery.short", "x": 64, "y": 86, "size": 16, "align": "left"},
    {"type": "value", "value": "battery.soc", "x": 340, "y": 86, "size": 18, "align": "right", "weight": "bold"},

    {"type": "icon", "icon": "grid", "x": 36, "y": 130, "color": "grid", "scale": 1.3},
    {"type": "value", "value": "grid.name", "x": 64, "y": 136, "size": 16, "align": "left"},
    {"type": "value", "value": "grid.state", "x": 120, "y": 136, "size": 12, "align": "left", "opacity": 0.7},
    {"type": "value", "value": "grid.power", "x": 340, "y": 136, "size": 18, "align": "right", "weight": "bold"},

    {"type": "line", "points": [[20, 156], [340, 156]], "width": 1, "opacity": 0.3},

    {"type": "icon", "icon": "house", "x": 36, "y": 182, "scale": 1.3},
    {"type": "value", "value": "house.name", "x": 64, "y": 188, "size": 16, "align": "left"},
    {"type": "value", "value": "house.power", "x": 340, "y": 188, "size": 18, "align": "right", "weight": "bold"}
  ]
}
```

## Unsere Designs als Vorlage

Du musst nicht bei null anfangen. Die fertigen Designs der Karte gibt es auch als Datei zum Abwandeln:

![Die Vorlagen Kreise, Kreise bei Nacht, Einfache Kacheln, Tablet und Mein Haus](../../assets/design-examples.png)

| Vorlage | Nachgebaut nach dem Design | Darin siehst du |
|---|---|---|
| [circles.json](../design-examples/circles.json) | *Standard*, ohne Himmel | Kreise, gebogene Linien mit wandernden Punkten, den bunten Ring ums Haus |
| [circles-night.json](../design-examples/circles-night.json) | *Dunkel* | dasselbe mit dunklem Hintergrund und eigenen Farben |
| [tiles.json](../design-examples/tiles.json) | *Schlicht* | Kacheln mit runden Ecken |
| [tablet.json](../../custom_components/smart_battery_planner/frontend/designs/tablet.json) | *Tablet*, das Original | große Zahlen, Texte unter dem Bild ausgeblendet |
| [my-house.json](../design-examples/my-house.json) | *Hausansicht* als Haus | unser Hausbild als Hintergrund, mit eigener Beschriftung |

Öffne eine Vorlage und klicke rechts über dem Text auf das Symbol mit den zwei Blättern (*Copy raw file*). Dann geht es
weiter wie [oben ab Schritt 2](#so-probierst-du-es-aus), nur fügst du statt des Beispiels die Vorlage ein. Gib der Datei einen eigenen Namen. Diese sind
schon vergeben: `tablet.json`, `standard.json`, `dark.json`, `simple.json`, `list.json` und
`house.json`. Ändere in der Zeile `name` auch den Text hinter `"de"`, zum Beispiel in `"Mein Design"`.
So heißt es dann in der Auswahl.

## So ist die Datei aufgebaut

Stell dir das Bild als Blatt Papier vor. `x` zählt von links nach rechts, `y` von oben nach unten. Im Beispiel ist das
Blatt 360 breit und 210 hoch. Die Karte vergrößert oder verkleinert es passend.

Achte auf diese Kleinigkeiten: Namen und Texte stehen in geraden Anführungszeichen, Zahlen ohne. Kommazahlen schreibst du
mit Punkt (`0.5`). Zwischen zwei Einträgen steht ein Komma, nach dem letzten keins.

**Oben** stehen die Angaben zum ganzen Bild:

| Angabe | Bedeutung |
|---|---|
| `name` | Name in der Auswahl. Englisch (`en`) muss sein, Deutsch (`de`) und andere Sprachen sind möglich |
| `author` | Dein Name bei GitHub, wenn du ihn nennen möchtest. Die Zeile kann auch wegfallen |
| `width`, `height` | Breite (200 bis 1000) und Höhe (100 bis 1000) |
| `background` | Farbe des Hintergrunds, oder `"house"` bzw. `"flat"` für unser Bild vom Haus oder von der Wohnung. Es wechselt mit Jahreszeit, Tageszeit und Wetter. Ohne die Angabe siehst du die Farbe der Karte |
| `colors` | Eigene Farben für `text`, `pv`, `grid`, `battery` und `device` (Geräte) |
| `details` | `false` lässt die Texte unter dem Bild weg (Herkunft des Stroms, Preis, nächster Schritt) |
| `devices` | Platz für Geräte wie Wallbox oder Wärmepumpe: linke obere Ecke (`x`, `y`) und Breite. Die Angabe muss sein. Im Beispiel beginnt der Platz bei 214, also knapp unter dem 210 hohen Blatt. Sind Geräte zu sehen, wird das Bild von selbst nach unten länger |

**Unter `elements`** steht, was auf dem Bild zu sehen ist. Was weiter unten in der Liste steht, liegt weiter vorn:

| `type` | Zeichnet | Nötige Angaben | Möglich |
|---|---|---|---|
| `value` | einen aktuellen Wert | `value`, `x`, `y` | `size`, `weight`, `align` |
| `text` | einen festen Text | `text`, `x`, `y` | `size`, `weight`, `align` |
| `icon` | ein Symbol: `pv`, `grid`, `battery` oder `house` | `icon`, `x`, `y` (Mitte) | `scale` (2 = doppelt so groß) |
| `rect` | ein Rechteck | `x`, `y`, `width`, `height` | `radius` (runde Ecken), `border` (Randfarbe), `border_width` |
| `circle` | einen Kreis | `x`, `y` (Mitte), `radius` | `border`, `border_width` |
| `line` | eine Linie durch mehrere Punkte | `points` | `width` (Dicke), `flow`, `curved` |
| `ring` | einen Ring, dessen Farben zeigen, woher das Haus seinen Strom bekommt | `x`, `y` (Mitte), `radius` | `width` (Dicke) |

- **Farben:** Bei jedem Eintrag kannst du `color` angeben, als Farbcode wie `"#1f2937"` (im Internet unter „Color Picker“
  zu finden) oder als Namen: `text`, `pv`, `grid`, `battery`, `device` oder `card` (Farbe der Karte).
- **Durchscheinend:** `opacity` ist eine Zahl zwischen `0` (unsichtbar) und `1` (deckend). Alle Werte dazwischen gehen auch,
  zum Beispiel `0.5` für halb durchscheinend. Schreibe sie mit Punkt statt Komma.
- **Schrift:** `size` ist die Größe, `weight` ist `normal` oder `bold` (fett). Mit `align` legst du fest, ob der Text bei
  `x` beginnt (`left`), endet (`right`) oder dort seine Mitte hat (`center`).
- **Nur zeigen, wenn vorhanden:** Nicht jeder hat Solarmodule oder eine Batterie. Ihre Werte und Symbole lässt die Karte
  dann von selbst weg. Gehört ein Text oder eine Form dazu, schreibe `"show": "pv"` oder `"show": "battery"` dazu.
- **Gebogene Linie:** Mit `"curved": true` und genau drei Punkten wird die Linie ein Bogen. Der mittlere Punkt zieht sie zu
  sich hin.
- **Fließender Strom:** Gibst du einer Linie `flow`, erscheint sie nur, solange dort Strom fließt, und Punkte wandern in
  Flussrichtung. Der erste Punkt der Linie gehört zum zuerst genannten Ende: `pvHouse` (PV zum Haus), `pvBattery`,
  `pvGrid`, `gridHouse`, `batteryHouse`, `gridBattery`. Strom aus der Batterie ins Netz läuft auf der Linie `gridBattery`
  rückwärts.

### Diese Werte gibt es

Die fetten muss jedes Design zeigen, auch wenn du selbst zum Beispiel keine Batterie hast. So passt es für alle:

| Wert | Beispiel |
|---|---|
| **`pv.power`**, `pv.name` | „390 W“, „PV“ |
| **`grid.power`**, **`grid.state`**, `grid.name` | „600 W“, „Bezug“ oder „Einspeisung“, „Netz“ |
| **`battery.soc`** (Ladestand) oder **`battery.power`** | „52 %“, „800 W“ |
| **`battery.short`** oder **`battery.state`** | „lädt 800 W“, „52 % · lädt“ |
| `battery.name` | „Batterie“ |
| `flow.pvHouse` und so weiter, für jeden Namen bei `flow` | „390 W“, leer, solange dort nichts fließt |
| **`house.power`**, `house.name` | „990 W“, „Haus“ |

## Dein Design beisteuern

Gefällt dir dein Design, können es alle bekommen. Kaputt machen kannst du dabei nichts: Du schickst uns nur einen Vorschlag
(bei GitHub heißt er *Pull Request*), und wir übernehmen ihn, wenn alles passt. Du brauchst dafür ein kostenloses Konto bei
[GitHub](https://github.com/signup), der Seite, auf der dieses Projekt liegt.

1. Sieh dir dein Design am Handy und am Computer an, mit Geräten und ohne. Sind alle Zahlen gut zu lesen?
2. Melde dich bei GitHub an und öffne den [Ordner mit den Designs](../../custom_components/smart_battery_planner/frontend/designs).
   Klicke oben rechts auf *Add file → Create new file*. Fragt GitHub, ob du eine eigene Kopie des Projekts anlegen willst (*Fork this repository*), bestätige das.
3. Gib oben den Dateinamen ein und füge den Inhalt deiner Datei in das große Feld ein.
4. Klicke oben rechts auf *Commit changes*, dann auf *Propose changes* und auf der nächsten Seite auf *Create pull
   request*. Im Textfeld kannst du ein Bild deines Designs einfügen. Klicke dann noch einmal auf *Create pull request*.

Danach sehen wir uns das Design an. Eine automatische Prüfung sucht nach Fehlern. Erlaubt ist nur, was auf dieser Seite
steht: Programmcode, Links und Bilder aus dem Internet lehnt sie ab. Hakt etwas, steht die Antwort auf derselben Seite, und
wir helfen dir. Mit der nächsten Version ist dein Design dabei.

Verwende keine Namen oder Logos von Herstellern. Das ganze Projekt darf jeder frei nutzen und verändern
([MIT-Lizenz](../../LICENSE)). Das gilt dann auch für dein Design.
