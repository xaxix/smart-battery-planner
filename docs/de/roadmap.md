# Roadmap

[English](../en/roadmap.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Hier siehst du, was beim Smart Battery Planner als Nächstes kommt. Die Liste folgt den Rückmeldungen der Nutzer und
kann sich ändern. Feste Termine gibt es nicht. Was schon fertig ist, steht im [Changelog](../../CHANGELOG.md). Hinter
*Details* findest du auf GitHub die genaue Beschreibung auf Englisch mit kurzer deutscher Zusammenfassung. Dort kannst
du auch mitreden.

## Version 2.1 – geplant

- **Netzbezug begrenzen:** Laden Auto und Batterie gleichzeitig, kann das den Hausanschluss stark belasten. Künftig
  gibst du auf Wunsch eine Grenze an, zum Beispiel 7 kW. Zieht dein Haus mehr aus dem Netz, lädt der Planer die
  Batterie langsamer oder macht eine Pause. Er bremst nur die Batterie, nicht das Auto oder andere Geräte. Verbrauchen
  sie allein schon mehr, wird die Grenze trotzdem überschritten. Sie ersetzt also nicht die Sicherungen im Haus. Ohne
  Ladestation fürs Auto (Wallbox) oder andere große Verbraucher brauchst du die Grenze meist nicht.

  Auf Wunsch wirst du zusätzlich eine Grenze je Phase angeben können. In vielen Häusern kommt der Strom über drei
  Leitungen an, die Phasen. Jede versorgt einen Teil der Geräte. Hängen Auto und Batterie an derselben Phase, kann
  diese überlastet sein, obwohl das ganze Haus noch unter seiner Grenze liegt. Auch dann lädt der Planer die Batterie
  langsamer oder macht eine Pause. Dafür muss dein Stromzähler in Home Assistant für jede Phase einen eigenen Wert
  liefern. Ohne diese Angaben gilt nur die Grenze für das ganze Haus.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/1)

- **Kurzbericht für Fragen im Forum:** Klappt etwas nicht, kopierst du künftig mit einem Knopf eine kurze Übersicht
  und fügst sie in deinen Beitrag ein. Darin stehen Version, Art deiner Anlage und aktuelle Warnungen, aber keine
  Namen deiner Sensoren und Geräte. Für schwierige Fälle gibt es weiterhin die ausführliche
  [Diagnose-Datei](sidebar.md#diagnose). [Details](https://github.com/xaxix/smart-battery-planner/issues/2)

- **Sehen, was das Halten kostet:** Hält die Batterie, gibt sie nichts ab und spart ihren Strom für später auf. Ganz
  ohne Verlust geht das nicht, denn Batterie und Wechselrichter verbrauchen selbst ein paar Watt. Künftig siehst du, wie
  viel das ausmacht: in Prozent Ladestand, in kWh und in Euro. Hält eine Batterie einen ganzen Tag, kann ihr Ladestand
  dadurch zum Beispiel um etwa 4 % sinken. Bei dir kann es mehr oder weniger sein. Der Verlust wird unter
  [Verlauf & Plan](sidebar.md#verlauf--plan) bei jedem geplanten Halten stehen, dazu je Monat in der
  [Bilanz](sidebar.md#bilanz) und pro Tag in der [Diagnose](sidebar.md#diagnose). Von der Ersparnis in der Bilanz ist er
  schon heute abgezogen, du musst nichts selbst abziehen.

  Weil in der Bilanz weitere Werte dazukommen, lässt sich dort der Kasten „Was bringt die Batterie?“ künftig auf- und
  zuklappen. Zugeklappt zeigt er weiterhin, wie viel du gespart hast.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/6)

- **Bilanz nach Jahren:** Die [Bilanz](sidebar.md#bilanz) zeigt bisher höchstens die letzten 12 Monate. Künftig bleiben
  alle Monate erhalten, und jedes Jahr bekommt eine eigene Summe, zum Beispiel für Ersparnis und geladenen Strom.
  Vergangene Jahre sind zugeklappt: Du siehst nur ihre Summe und klappst sie auf, wenn du die einzelnen Monate sehen
  willst. Ganz unten steht die Summe aller Jahre.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/7)

## Version 2.2 – geplant

- **Auf einen Blick sehen, welche Geräte gerade Strom ziehen:** Die Karte [Energiefluss](cards.md#karte-energiefluss)
  zeigt im Dashboard, wie der Strom zwischen Solarmodulen, Batterie, Netz und Haus fließt. Künftig kannst du dort auch
  Wärmepumpe, Wallbox (Ladestation fürs Auto) und Haushaltsgeräte als eigene kleine Kreise einblenden. Beim Haus steht
  dann nur noch, was alle anderen Geräte zusammen verbrauchen. Beispiel: Dein Haus verbraucht 2.500 W, davon die
  Wärmepumpe 2.000 W. Dann zeigt die Karte 2.000 W bei der Wärmepumpe und 500 W beim Haus. Voraussetzung: Home
  Assistant kennt den aktuellen Verbrauch des Geräts, zum Beispiel über eine Steckdose mit Strommessung. Du wählst, ob
  die Geräte immer zu sehen sind oder nur, solange sie Strom brauchen. Außerdem kannst du anzeigen lassen, wie viel
  Solarstrom heute und morgen erwartet wird. Alles davon ist zuerst ausgeschaltet, deine Karte bleibt also, wie sie
  ist. [Details](https://github.com/xaxix/smart-battery-planner/issues/10)

- **Aussehen der Karte „Energiefluss“ wählen:** Die Karte zeigt, woher dein Strom gerade kommt und wohin er fließt.
  Künftig wirst du in den Einstellungen der Karte zwischen sechs Designs wählen können: die Karte wie heute, große Zahlen
  mit wenig Text für ein Tablet an der Wand, eine dunkle Ansicht mit leuchtenden Linien, einfache Kacheln, eine Liste
  und eine fotorealistische *Hausansicht*. Die Werte sind in allen Designs gleich, nur die Darstellung ändert sich. Wenn du
  nichts umstellst, bleibt die Karte, wie sie ist.

  Für die *Hausansicht* wählst du ein Haus oder eine Wohnung mit Balkon. Im Bild stehen die aktuellen Werte von Netz,
  Solarmodulen, Haus und Batterie, darunter Geräte wie Wallbox oder Wärmepumpe. Das Bild wechselt von selbst mit
  Jahreszeit und Tageszeit, auf Wunsch auch mit dem Wetter, zum Beispiel bei Schnee, Regen oder Nebel. Dafür nutzt die
  Karte die Wettervorhersage aus Home Assistant. Ohne sie richtet sich das Bild nur nach Jahreszeit und Tageszeit.

  Hast du eine Idee für ein eigenes Design? Du wirst es auf GitHub, der Projektseite im Internet, einreichen können. Dafür
  passt du eine Vorlage an, zum Beispiel Farben und Anordnung, und musst nicht programmieren. Hier steht die
  [Anleitung](designs.md). [Details](https://github.com/xaxix/smart-battery-planner/issues/11)

- **Weitere Sprachen:** Bisher gibt es die Oberfläche auf Deutsch und Englisch. Später soll jeder eine Übersetzung
  beisteuern können, zum Beispiel für Niederländisch oder Französisch. Dafür wirst du nur die englischen Texte
  übersetzen und auf GitHub einreichen, ganz ohne Programmieren. Du brauchst dort ein kostenloses Konto. Was noch
  nicht übersetzt ist, erscheint auf Englisch. Die Anleitung folgt, sobald es so weit ist.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/3)

- **Lohnt sich die Planung? Mehr Vergleiche in der Bilanz:** Die Seite [Bilanz](sidebar.md#bilanz) in der Seitenleiste
  zeigt schon, was du im Vergleich zu einem Haus ohne Batterie sparst. Daneben stehen zwei einfachere
  Batterien zum Vergleich: eine, die nur Solarstrom speichert, und eine, die per Zeitschaltung zu den günstigsten
  Stunden lädt. Zwei Vergleiche sollen dazukommen:
  - Was hättest du gespart, wenn die Batterie jede Nacht auf einen festen Stand geladen worden wäre, zum Beispiel auf
    70 % oder 100 %?
  - Du kannst den Planer auch nur Empfehlungen geben lassen, ohne dass er die Batterie steuert. Was hättest du gespart,
    wenn er sie gesteuert hätte?

  [Details](https://github.com/xaxix/smart-battery-planner/issues/5)

- **Wechselnde Vergütung fürs Einspeisen:** Für Solarstrom, den du nicht verbrauchst und ins Netz abgibst, bekommst du
  Geld. Bisher trägst du dafür einen festen Betrag je kWh ein. In manchen Verträgen ändert er sich aber im Laufe des
  Tages. Künftig kannst du stattdessen einen Sensor aus Home Assistant auswählen, der die wechselnden Beträge kennt, zum
  Beispiel von der Integration deines Stromanbieters. Dann erkennt der Planer, wann sich das Einspeisen lohnt und wann
  er den Solarstrom besser in der Batterie speichert. Auch die Ersparnis und die Seite [Bilanz](sidebar.md#bilanz)
  rechnen damit. Bekommst du fürs Einspeisen einen festen Betrag, ändert sich für dich nichts, auch wenn du beim
  Stromkauf einen dynamischen Tarif hast. [Details](https://github.com/xaxix/smart-battery-planner/issues/8)

- **Auto laden, ohne den Hausanschluss zu überlasten:** Mit Version 2.1 kannst du angeben, wie viel Leistung dein Haus
  höchstens aus dem Netz ziehen soll (siehe oben, *Netzbezug begrenzen*). Diese Grenze bremst aber nur die Batterie, nicht
  das Auto. Künftig zeigt dir ein Sensor, wie viel Leistung bis zur Grenze noch frei ist. Beispiel: Deine Grenze liegt bei
  7 kW, dein Haus zieht gerade 4 kW, und die Batterie lädt nicht. Dann zeigt der Sensor 3 kW. Reicht die Leistung nicht
  für beide, hat das Auto Vorrang: Der Planer lädt die Batterie langsamer oder macht eine Pause.

  Der Planer steuert das Auto nicht selbst, er liefert nur den Wert dafür. Damit kannst du in Home Assistant eine eigene
  Automation bauen, also einen Ablauf, der das Auto schneller oder langsamer lädt. Voraussetzung: Home Assistant kann die
  Ladeleistung deiner Ladestation (Wallbox) verstellen.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/12)

## Version 2.3 – geplant

- **Andere beliebte Karten ohne Mühe einrichten:** Viele nutzen im Dashboard die Karten *Power Flow Card Plus* (Leistung
  jetzt) oder *Energy Flow Card Plus* (Energie eines Zeitraums, zum Beispiel heute). Bisher musst du dafür jeden Sensor
  selbst heraussuchen. Künftig kopierst du in der Seitenleiste einen fertigen Text, in dem deine Sensoren schon stehen,
  und fügst ihn im Dashboard ein. Die Karten stammen vom Entwickler flixlix und gehören nicht zum Batterieplaner, du
  installierst sie vorher selbst über HACS. [Details](https://github.com/xaxix/smart-battery-planner/issues/14)

- **Werte direkt an Wärmepumpe und Wallbox:** Das Design *Hausansicht* der Karte [Energiefluss](cards.md#karte-energiefluss)
  zeigt beide Geräte im Bild, ihr Verbrauch steht aber darunter. Künftig steht er direkt am Gerät, so wie bei Netz,
  Solarmodulen, Haus und Batterie. [Details](https://github.com/xaxix/smart-battery-planner/issues/15)

## In Prüfung

Neue Rechenwege für Vorhersage und Planung laufen künftig erst still mit: Der Planer rechnet sie nebenbei aus und vergleicht
sie mit dem, was wirklich passiert ist. An deiner Batterie ändert sich dadurch nichts. Erst wenn der neue Weg
nachweislich besser ist, wird er eingeschaltet.

- **Reserve für trübe Tage:** Die Vorhersage für den Solarstrom liegt manchmal daneben. Der Planer vergleicht viele
  Möglichkeiten, wann und wie viel die Batterie lädt. Sind zwei fast gleich teuer, könnte er die nehmen, bei der mehr
  Strom in der Batterie bleibt, falls die Sonne weniger scheint als erwartet. Ab Version 2.1 soll das still mitlaufen.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/4)

## Deine Idee

Schreib sie ins
[Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
oder lege auf GitHub einen Eintrag an, dort [Issue](https://github.com/xaxix/smart-battery-planner/issues) genannt. Am meisten hilft eine kurze
Beschreibung deiner Anlage und was dir fehlt.
