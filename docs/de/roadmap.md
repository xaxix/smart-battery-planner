# Roadmap

[English](../en/roadmap.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Hier siehst du, was beim Smart Battery Planner als Nächstes kommt. Die Liste folgt den Rückmeldungen der Nutzer und
kann sich ändern. Feste Termine gibt es nicht. Was schon fertig ist, steht im [Changelog](../../CHANGELOG.md). Hinter
*Details* findest du auf GitHub die genaue Beschreibung auf Englisch mit kurzer deutscher Zusammenfassung. Dort kannst
du auch mitreden.

## Version 2.3 – geplant

- **Andere beliebte Karten ohne Mühe einrichten:** Viele nutzen im Dashboard die Karten *Power Flow Card Plus* (Leistung
  jetzt) oder *Energy Flow Card Plus* (Energie eines Zeitraums, zum Beispiel heute). Bisher musst du dafür jeden Sensor
  selbst heraussuchen. Künftig kopierst du in der Seitenleiste einen fertigen Text, in dem deine Sensoren schon stehen,
  und fügst ihn im Dashboard ein. Die Karten stammen vom Entwickler flixlix und gehören nicht zum Batterieplaner, du
  installierst sie vorher selbst über HACS. [Details](https://github.com/xaxix/smart-battery-planner/issues/14)

- **Werte direkt an Wärmepumpe und Wallbox:** Das Design *Hausansicht* der Karte [Energiefluss](cards.md#karte-energiefluss)
  zeigt beide Geräte im Bild, ihr Verbrauch steht aber darunter. Künftig steht er direkt am Gerät, so wie bei Netz,
  Solarmodulen, Haus und Batterie. [Details](https://github.com/xaxix/smart-battery-planner/issues/15)

- **Fairer Vergleich mit der Zeitschaltung:** Die [Bilanz](sidebar.md#bilanz) vergleicht die Planung mit einer einfachen
  Zeitschaltung, die immer in den günstigsten Stunden des Tages lädt. Sie kennt dabei schon den Solarstrom der nächsten
  24 Stunden, weil sie im Nachhinein berechnet wird. Der Batterieplaner musste ihn vorher schätzen.
  Deshalb kann die Zeitschaltung bisher etwas zu gut abschneiden. Künftig rechnen beide mit derselben Solarvorhersage.
  Das gilt für die Zeit ab dem Update auf 2.2, denn erst ab da hebt der Batterieplaner seine
  Vorhersagen dafür auf. [Details](https://github.com/xaxix/smart-battery-planner/issues/13)

- **Sehen, woher die Messwerte kommen:** Die Übersicht in der [Seitenleiste](sidebar.md) zeigt den *Gemessenen
  Wirkungsgrad* (wie viel vom geladenen Strom wieder aus der Batterie herauskommt) und wie gut die *PV-Prognose* zur
  Wirklichkeit passt. Künftig tippst du darauf und siehst die einzelnen Messungen mit Datum und kWh, beim Wirkungsgrad also,
  wie viel Strom in die Batterie hinein- und wieder herausgeflossen ist. Bei der PV-Prognose
  stehen Vorhersage und Erzeugung für jeden Tag nebeneinander. Hast du mehrere Batterien oder PV-Anlagen, wechselst du
  zwischen *Gesamt* und einem einzelnen Gerät. [Details](https://github.com/xaxix/smart-battery-planner/issues/16)

## In Prüfung

Neue Rechenwege für Vorhersage und Planung laufen erst still mit: Der Planer rechnet sie nebenbei aus und vergleicht
sie mit dem, was wirklich passiert ist. An deiner Batterie ändert sich dadurch nichts. Erst wenn der neue Weg
nachweislich besser ist, wird er eingeschaltet.

- **Reserve für trübe Tage:** Die Vorhersage für den Solarstrom liegt manchmal daneben. Der Planer vergleicht viele
  Möglichkeiten, wann und wie viel die Batterie lädt. Sind zwei fast gleich teuer, könnte er die nehmen, bei der mehr
  Strom in der Batterie bleibt, falls die Sonne weniger scheint als erwartet. Seit Version 2.2 läuft das still mit.
  [Details](https://github.com/xaxix/smart-battery-planner/issues/4)

## Deine Idee

Schreib sie ins
[Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
oder lege auf GitHub einen Eintrag an, dort [Issue](https://github.com/xaxix/smart-battery-planner/issues) genannt. Am meisten hilft eine kurze
Beschreibung deiner Anlage und was dir fehlt.
