# Changelog

Alle wichtigen Änderungen je Version. Format angelehnt an [Keep a Changelog](https://keepachangelog.com/de/).

## [2.2.0] – unveröffentlicht

Eine Version 2.1 gab es nur zum Testen. Alles daraus ist hier enthalten.

### Bitte nach dem Update prüfen

Hält deine Batterie wie gewünscht und steht in der Seitenleiste unter *Batterieplaner → Diagnose* kein Hinweis, musst du
nichts tun.

- **Hat deine Batterie beim Halten Strom abgegeben, obwohl sie ihn für später aufsparen soll?** Das passierte bei
  Sonne an manchen Anlagen, zum Beispiel mit Hybrid-Wechselrichter (ein fest eingebautes Gerät für Module und
  Batterie, etwa von Huawei) oder wenn die Module einen eigenen Wechselrichter haben. Meist erkennt der Batterieplaner
  jetzt selbst, wie dein Solarstrom ins Haus kommt. Ist er unsicher, steht in der *Diagnose* ein Hinweis. Beantworte
  dann unter *Batterieplaner → Geräte → PV-Anlage* die Frage „Begrenzt die Entladeleistung auch diesen Solarstrom?“.
  Haben die Module einen eigenen Wechselrichter, wähle *Nein*. Hängen sie am selben Gerät wie die Batterie, zum
  Beispiel am EcoFlow PowerStream, wähle *Ja*.
- **Du hast einen Hybrid-Wechselrichter, und beim Halten kommt kein Solarstrom mehr ins Haus?** Das kann bei wenigen
  Geräten vorkommen. Öffne dann *Batterieplaner → Geräte → PV-Anlage → Erweiterte Einstellungen* und beantworte
  dieselbe Frage mit *Ja*.
- **Die Bilanz wird einmal neu berechnet,** sobald du sie öffnest. Das kann einen Moment dauern. Hattest du in
  vergangenen Jahren andere Einstellungen, können sich die Zahlen für diese Jahre leicht ändern.

### Neu: Karte „Energiefluss“
- **Aussehen wählen:** Die Karte zeigt, woher dein Strom gerade kommt und wohin er fließt. Im neuen Feld *Design* hast
  du sechs zur Auswahl: *Standard* (wie bisher), *Tablet* mit großen Zahlen, *Dunkel*, *Schlicht*, *Liste* und
  *Hausansicht*. Du findest es im Dashboard: oben rechts auf den Stift, dann an der Karte auf *Bearbeiten*. Ohne
  Änderung bleibt die Karte, wie sie ist.
- **Dein Zuhause als Bild:** Die *Hausansicht* zeigt ein fotorealistisches Haus oder eine Wohnung mit Balkon und den
  aktuellen Werten. Das Bild wechselt mit Jahreszeit und Tageszeit, auf Wunsch auch mit dem Wetter.
- **Selbst gestalten:** Du kannst ein eigenes Design in einer Textdatei beschreiben, ohne zu programmieren. Es bleibt
  bei Updates erhalten. Schritte und Vorlagen stehen in der
  [Anleitung](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/designs.md).
- **Sehen, welche Geräte gerade Strom brauchen:** Wärmepumpe, Ladestation fürs Auto (Wallbox), weitere Großverbraucher
  und Haushaltsgeräte lassen sich einzeln anzeigen, jedes mit eigenem Symbol. Du stellst das in der Karte unter
  *Geräte* ein. Die Leistung der Großverbraucher wird dann vom Haus abgezogen.
- **Erwarteter Solarstrom:** Auf Wunsch steht in der Karte, wie viel für heute und morgen vorhergesagt ist. Dafür muss
  bei deiner PV-Anlage das Feld *PV-Prognose* ausgefüllt sein. Die Werte können von deinem Vorhersagedienst abweichen,
  weil der Batterieplaner sie an deine gemessene Erzeugung anpasst.

### Neu: Kosten und Bilanz
- **Sehen, ob sich die Planung lohnt:** Die *Bilanz* in der Seitenleiste zeigt jetzt auch, was der Strom gekostet
  hätte, wenn deine Batterie einfach jede Nacht auf 70 % oder auf 100 % geladen worden wäre.
- **Erst ansehen, dann steuern lassen:** Im Modus *Nur empfehlen* zeigt der Planer nur an, was er tun würde, und
  steuert die Batterie nicht. Du wählst ihn unter *Batterieplaner → Übersicht* auf der Kachel *Modus*. Die *Bilanz*
  zeigt dann, was du ungefähr gespart hättest, wenn die Batterie den Empfehlungen gefolgt wäre. Gezählt wird ab diesem
  Update.
- **Alle Jahre:** Bisher zeigte die *Bilanz* höchstens 12 Monate. Jetzt bleiben alle Monate erhalten, und jedes Jahr
  hat eine eigene Summe. Änderst du eine Einstellung, rechnet sie nur das laufende Jahr neu.
- **Sehen, was das Halten kostet:** Auch beim Halten verbrauchen Batterie und Wechselrichter ein paar Watt. Wie viel
  dadurch ungefähr verloren geht, steht jetzt unter *Verlauf & Plan*, in der *Bilanz* und in der *Diagnose*.
- **Wechselnde Vergütung fürs Einspeisen:** Ändert sich der Betrag für deinen eingespeisten Solarstrom im Laufe des
  Tages, kannst du jetzt einen Sensor dafür auswählen. Ist der Betrag hoch und scheint später noch genug Sonne, geht
  der Solarstrom zuerst ins Netz, und die Batterie lädt danach. Stelle dazu unter *Batterieplaner → Einstellungen →
  Strompreis* die *Einspeisevergütung* um und speichere, dann erscheint das Feld für den Sensor.

### Neu: Auto und Batterie gleichzeitig laden
- **Netzbezug begrenzen:** Das brauchst du nur, wenn große Verbraucher wie ein Auto gleichzeitig mit der Batterie
  laden. Sonst lass das Feld leer, dann ändert sich nichts. Gib an, wie viel dein Haus höchstens aus dem Netz ziehen
  soll, zum Beispiel 7 kW. Wird es mehr, lädt die Batterie langsamer oder macht Pause. Den passenden Wert nennt dir
  ein Elektriker. Das Feld heißt *Höchster Netzbezug (ganzes Haus)* und steht unter *Batterieplaner → Geräte →
  Stromzähler → Erweiterte Einstellungen*. Gebremst wird nur die Batterie, nicht das Auto. Die Grenze ersetzt also
  keine Sicherung. [Mehr
  dazu](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/devices.md#netzbezug-begrenzen)
- **Freie Leistung für das Auto:** Hast du diese Grenze eingetragen, zeigt ein neuer Sensor, wie viel Watt dein Auto
  gerade zusätzlich laden darf. Damit kann eine eigene Automation die Ladestation steuern, siehe
  [Beispiel](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/entities.md#auto-mit-der-freien-leistung-laden).

### Neu: außerdem
- **Schneller Hilfe im Forum:** Unter *Batterieplaner → Diagnose → Kurzbericht erstellen* kopierst du eine kurze
  Übersicht für deinen Beitrag. Sie enthält keine Namen deiner Sensoren und Geräte.
- **Sehen, wann der Planer auf Abwesenheit umgestellt hat:** Der Sensor *Lange Abwesenheit* ist an, solange der Planer
  nur mit dem Strom rechnet, den dein Haus immer braucht, zum Beispiel für den Kühlschrank. Es gibt ihn, wenn du unter
  *Batterieplaner → Einstellungen → Hausverbrauch* bei *Anwesenheit* etwas ausgewählt hast.
- **Weitere Sprachen möglich:** Jeder kann eine Übersetzung beisteuern, ohne zu programmieren. So geht es:
  [Anleitung](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/translating.md).

### Behoben
- **Vorhersage für Solarstrom zu niedrig, wenn du einen Faktor eingetragen hast:** Der *Faktor PV-Prognose* konnte
  doppelt zählen. Jetzt zählt er einmal. Du musst nichts tun.
- **Neue Karten blieben leer oder zeigten „0.0“:** Beim Hinzufügen war manchmal der falsche Sensor ausgewählt. Hast du
  noch so eine Karte, klicke an ihr auf *Bearbeiten* und wähle ganz oben den Sensor *Aktion* deines Batterieplaners.
- **Texte liefen bei großer Schrift ineinander:** In der Karte „Energiefluss“ stehen sie jetzt untereinander.
- **Zu wenig Solarstrom erwartet, nachdem Home Assistant neu gestartet wurde:** Hast du mehrere Vorhersagen ausgewählt,
  zum Beispiel eine je Dachseite, zählte der Batterieplaner bis zu 30 Minuten lang nur einen Teil davon zusammen und
  konnte deshalb unnötig aus dem Netz laden. Jetzt fragt er alle 5 Minuten nach, bis alle da sind.
- **Falscher Hinweis „Laden aus dem Netz ist nicht eingerichtet“:** Er stand in der *Diagnose*, obwohl alles eingerichtet
  war. Betroffen waren Anlagen, bei denen der Batterieplaner zum Laden den Betriebsmodus des Wechselrichters umschaltet.
- **Falsche Warnung bei fast voller Batterie:** In der *Diagnose* steht nicht mehr, dass sich Laden lohnen könnte,
  wenn kaum noch Strom in die Batterie passt.

### Noch nicht an vielen Anlagen erprobt
- Das betrifft dich nur, wenn du einen Hybrid-Wechselrichter hast, eine Grenze für den Netzbezug einträgst oder eine
  wechselnde Vergütung nutzt. Diese drei Fälle sind bisher vor allem in Simulationen geprüft. Vergleiche in den ersten
  Tagen unter *Batterieplaner → Verlauf & Plan*, ob deine Batterie wie geplant lädt und hält. Stimmt etwas nicht,
  schreib ins
  [Forum](https://community.home-assistant.io/t/smart-battery-planner-price-pv-consumption-aware-home-battery-planning-that-copes-with-cloud-outages-ecoflow-and-any-other-brand/1037372)
  und füge den Kurzbericht ein.

## [2.2.0b4] – unveröffentlicht

Vorabversion zum Testen. Sie enthält auch alles aus den früheren Vorabversionen 2.1 und 2.2.

### Geändert
- **Bilanz erklärt den Vergleich mit der Zeitschaltung besser:** Manchmal steht dort, dass eine einfache Zeitschaltung
  günstiger gewesen wäre als die Planung. Sie hat aber einen Vorteil: Sie wird im Nachhinein berechnet und weiß deshalb
  schon, wie viel Solarstrom in den nächsten 24 Stunden kommt. Der Batterieplaner musste das vorher schätzen. Das steht
  jetzt in der Seitenleiste unter *Batterieplaner → Bilanz* im Text unter den Balken.

### Behoben
- **Zu wenig Solarstrom erwartet, nachdem Home Assistant neu gestartet wurde:** Hast du mehrere Vorhersagen ausgewählt,
  zum Beispiel eine je Dachseite, sind sie nach einem Neustart nicht alle gleichzeitig bereit. Der Batterieplaner zählte
  dann bis zu 30 Minuten lang nur einen Teil zusammen und konnte deshalb unnötig aus dem Netz laden. Jetzt fragt er alle
  5 Minuten nach, bis alle da sind.
- **Falscher Hinweis „Laden aus dem Netz ist nicht eingerichtet“:** Er stand in der *Diagnose* und im Kurzbericht,
  obwohl alles eingerichtet war. Betroffen waren Anlagen, bei denen der Batterieplaner zum Laden den Betriebsmodus des
  Wechselrichters umschaltet. Geladen wurde trotzdem richtig, du musst nichts ändern.

## [2.2.0b3] – 2027-01-01

Vorabversion zum Testen. Sie enthält auch alles aus 2.2.0b1, 2.2.0b2, 2.1.0b1 und 2.1.0b2.

### Geändert
- **Eigene Designs bleiben bei Updates erhalten:** Hast du die Karte „Energiefluss“ selbst gestaltet, löschte bisher jedes
  Update deine Datei. Jetzt gibt es dafür einen eigenen Ordner, den kein Update anfasst. Du findest ihn zum Beispiel mit der
  App *File editor*: oben links auf das Ordnersymbol klicken, dann auf `smart_battery_planner` und `designs`. **Hast du in
  2.2.0b2 schon ein eigenes Design gespeichert, sichere die Datei vor dem Update** und lege sie danach im neuen Ordner
  wieder an. Die Schritte stehen in der
  [Anleitung](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/designs.md).

## [2.2.0b2] – 2027-01-01

Vorabversion zum Testen. Sie enthält auch alles aus 2.2.0b1, 2.1.0b1 und 2.1.0b2.

### Neu
- **Neues Design „Liste“ für die Karte „Energiefluss“:** Solarstrom, Batterie, Netz und Haus stehen untereinander auf
  dunklem Grund, links das Symbol, rechts die Zahl. Du wählst es beim Bearbeiten der Karte unter *Design*.
- **Die Karte „Energiefluss“ selbst gestalten:** Gefällt dir keines der fertigen Designs, kannst du ein eigenes
  entwerfen. Du legst in einer Textdatei fest, was wo zu sehen ist und in welcher Farbe, und wählst dein Design dann in der
  Karte aus. Programmieren musst du nicht. Die Schritte und unsere eigenen Designs als Vorlage stehen in der
  [Anleitung](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/designs.md). Wichtig: Jedes Update des
  Batterieplaners löscht deine Datei, bewahre also eine Kopie auf. Du kannst uns dein Design auch schicken, dann gehört es
  ab einer späteren Version für alle dazu.

### Geändert
- **Waschmaschine, Trockner und Spülmaschine unterscheiden:** In der Karte „Energiefluss“ hatten alle drei dasselbe
  Symbol. Jetzt hat jedes Gerät ein eigenes: Trommel mit Wasser, warme Luft, Glas mit Teller. Die Karte erkennt sie am
  Namen, zum Beispiel „Trockner“. Alle Geräte erscheinen außerdem in Orange statt in Pink.
- **Klarer, was die Schriftgröße in der Karte „Energiefluss“ ändert:** Sie gilt nur für die Texte über und unter dem
  Bild, und so heißt das Feld jetzt auch. Die Zahlen im Bild werden größer, wenn die Karte breiter ist. Besonders große
  Zahlen zeigt das Design *Tablet*.
- **Sehen, dass das Kopieren geklappt hat:** Kopierst du den Kurzbericht fürs Forum (Seitenleiste: *Batterieplaner →
  Diagnose → Kurzbericht erstellen → Kopieren*), erscheint jetzt am unteren Bildschirmrand kurz die Meldung „In
  Zwischenablage kopiert“. Bisher stand das nur klein unter dem Text und war am Handy leicht zu übersehen.

### Behoben
- **Neue Karten zeigen sofort deinen Batterieplaner:** Hast du im Dashboard eine Karte des Batterieplaners hinzugefügt,
  war manchmal der falsche Sensor ausgewählt, zum Beispiel einer für die Solarvorhersage. Die Karte blieb dann leer oder
  zeigte „0.0“. Jetzt ist gleich der richtige Sensor ausgewählt. Hast du so eine leere Karte schon im Dashboard,
  klicke oben rechts auf den Stift und dann an der Karte auf *Bearbeiten*. Wähle ganz oben den Sensor *Aktion* mit dem
  Namen deines Batterieplaners.
- **Texte laufen bei großer Schrift nicht mehr ineinander:** Hattest du in der Karte „Energiefluss“ eine große Schrift
  eingestellt, überdeckten sich unten *Preis*, *Ladestand* und *Ersparnis*. Jetzt stehen sie dann untereinander.
- **Keine falsche Warnung mehr, wenn die Batterie fast voll ist:** In der *Diagnose* stand manchmal „Laden könnte sich
  lohnen, ist aber nicht geplant“, obwohl in die Batterie kaum noch Strom passte. Jetzt steht dort, dass Laden nicht
  nötig ist, weil die Batterie fast voll ist. Geladen und entladen wird wie bisher.

## [2.2.0b1] – 2027-01-01

Vorabversion zum Testen. Sie enthält auch alles aus 2.1.0b1 und 2.1.0b2.

### Neu
- **Aussehen der Karte „Energiefluss“ wählen:** Die Karte zeigt, woher dein Strom gerade kommt und wohin er fließt. Sie
  hat jetzt das Feld *Design*: *Standard* (wie bisher), *Tablet* mit großen Zahlen, *Dunkel*, *Schlicht* mit einfachen
  Kacheln und die *Hausansicht*. Du findest es im Dashboard: oben rechts auf den Stift, dann an der Karte auf
  *Bearbeiten*. Wenn du nichts umstellst, bleibt die Karte, wie sie ist.
- **Dein Zuhause als Bild:** Die *Hausansicht* zeigt ein fotorealistisches Haus oder eine Wohnung mit Balkon, mit den
  aktuellen Werten an der passenden Stelle. Das Bild wechselt von selbst mit Jahreszeit und Tageszeit. Wählst du dort
  deinen Wetterdienst aus, regnet oder gewittert es auch im Bild.
- **Sehen, welche Geräte gerade Strom brauchen:** Die Karte kann Wärmepumpe, Wallbox, weitere Großverbraucher und
  Haushaltsgeräte einzeln zeigen, immer oder nur, solange sie Strom brauchen. Du stellst das in der Karte unter *Geräte*
  ein. Die Leistung von Wärmepumpe, Wallbox und weiteren Großverbrauchern wird dann vom Haus abgezogen: Braucht das Haus
  3 kW und die Wallbox davon 2 kW, steht am Haus 1 kW. Bei Haushaltsgeräten steht, bis wann sie laufen.
- **Erwarteten Solarstrom anzeigen:** Auf Wunsch steht in der Karte, wie viel Solarstrom für heute und morgen
  vorhergesagt ist. Dafür muss bei deiner PV-Anlage das Feld *PV-Prognose* ausgefüllt sein (Seitenleiste:
  *Batterieplaner → Geräte → PV-Anlage*).
- **Mehr verdienen, wenn sich deine Einspeisevergütung im Laufe des Tages ändert:** Bisher konntest du für eingespeisten
  Solarstrom nur einen festen Betrag eintragen. Jetzt kannst du stattdessen einen Sensor mit den wechselnden Beträgen
  auswählen. Stelle dazu in der Seitenleiste unter *Batterieplaner → Einstellungen → Strompreis* die
  *Einspeisevergütung* um und speichere, dann erscheint das Feld für den Sensor. Ist die Vergütung gerade
  hoch und scheint später noch genug Sonne, geht der Solarstrom zuerst ins Netz, und die Batterie lädt danach. Ersparnis
  und Bilanz rechnen mit den wechselnden Beträgen. Bekommst du einen festen Betrag, ändert sich nichts.
- **Sehen, ob sich die Planung lohnt:** Die *Bilanz* in der Seitenleiste zeigt jetzt auch, was der Strom gekostet hätte,
  wenn deine Batterie einfach jede Nacht auf 70 % oder auf 100 % geladen worden wäre.
- **Erst ansehen, dann steuern lassen:** Gibt der Planer bei dir nur Empfehlungen (Modus *Nur empfehlen*), zeigt die
  *Bilanz* jetzt, was du ungefähr gespart hättest, wenn die Batterie ihnen gefolgt wäre. Gezählt wird ab diesem Update.
- **Auto laden, ohne den Hausanschluss zu überlasten:** Hast du einen *Höchsten Netzbezug*
  eingetragen (Seitenleiste: *Batterieplaner → Geräte → Stromzähler → Erweiterte Einstellungen*), zeigt der neue
  Sensor *Freie Leistung für das Auto*, wie viel Watt dein Auto gerade zusätzlich laden darf. Damit kann
  eine eigene Automation die Ladestation (Wallbox) steuern. Ein Beispiel zum Kopieren steht in der
  [Anleitung](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/entities.md#auto-mit-der-freien-leistung-laden).
- **Weitere Sprachen möglich:** Jeder kann jetzt eine Übersetzung beisteuern, ganz ohne Programmieren. Was noch nicht
  übersetzt ist, erscheint auf Englisch. So geht es:
  [Anleitung](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/translating.md).

### Geändert
- Die Bilanz wird nach dem Update einmal neu berechnet, damit die neuen Vergleiche auch für vergangene Monate da sind. Das
  passiert von selbst, sobald du sie öffnest, und kann einen Moment dauern. Hast du in vergangenen Jahren andere
  Einstellungen gehabt, können sich die Zahlen für diese Jahre leicht ändern.

### Bitte testen
- Öffne die *Bilanz*: Sind die Vergleiche verständlich, und passen die Zahlen zu dem, was du erwartest?
- Passt die Karte auf deinem Handy und Tablet, und stimmen die Werte? Welches Design nutzt du, und was fehlt dir?

## [2.1.0b2] – 2026-12-30

Vorabversion zum Testen. Läuft sie ruhig, folgt die fertige Version 2.1.0.

### Neu
- **Sehen, wann der Planer auf Abwesenheit umgestellt hat:** Der neue Sensor *Lange Abwesenheit* ist an, solange der
  Batterieplaner nur mit dem Strom rechnet, den dein Haus immer braucht, zum Beispiel für Kühlschrank und Router. Das
  macht er, wenn du länger weg bist: Der Sensor geht erst an, wenn die *Mindestdauer der Abwesenheit* vorbei ist (24
  Stunden, wenn du nichts geändert hast). Hast du eigene Zustände wie „lange Abwesenheit“ ausgewählt, geht er sofort
  an. Er geht wieder aus, wenn du zurück bist. Du findest ihn unter *Einstellungen → Geräte & Dienste → Smart Battery
  Planner* in der Liste der Entitäten, also der Sensoren und Schalter. Klicke ihn dort an, um zu sehen, von wann bis
  wann er an war. Es gibt ihn nur, wenn in der Seitenleiste unter *Batterieplaner → Einstellungen → Hausverbrauch* bei
  *Anwesenheit* etwas ausgewählt ist, zum Beispiel deine Person.
- **Auch im Rückblick sehen, was das Halten gekostet hat:** Beim Halten gibt die Batterie nichts ab und spart ihren
  Strom für später auf. Batterie und Wechselrichter verbrauchen dabei selbst ein paar Watt. Wie viel dadurch ungefähr
  verloren geht, stand unter *Batterieplaner → Verlauf & Plan* bisher nur bei geplantem Halten, jetzt auch bei
  vergangenem. Ein Beispiel: „Während des Haltens verlor die Batterie ungefähr 0,12 kWh (3,0 % einer vollen Batterie),
  0,03 €.“ Der Wert ist geschätzt, der angezeigte Ladestand kann etwas mehr oder weniger gefallen sein.

### Behoben
- **Batterie entlud beim Halten, wenn die Sonne schien:** Beim Halten soll die Batterie nichts abgeben. An manchen
  Anlagen gab sie trotzdem so viel ab, wie die Solarmodule gerade erzeugten: bei Modulen mit eigenem Wechselrichter
  und bei Hybrid-Wechselrichtern, also fest eingebauten Geräten für Module und Batterie, zum Beispiel von Huawei.
  Meist erkennt der Batterieplaner jetzt selbst, wie dein Solarstrom ins Haus kommt. Ist er unsicher, steht unter
  *Batterieplaner → Diagnose* ein Hinweis. Beantworte dann unter *Batterieplaner → Geräte → PV-Anlage* die Frage
  „Begrenzt die Entladeleistung auch diesen Solarstrom?“. Haben die Module einen eigenen Wechselrichter, wähle *Nein*.
- **Nach dem Update prüfen, wenn du einen Hybrid-Wechselrichter hast:** Bei wenigen Geräten begrenzt die
  Entladeleistung auch den Solarstrom. Kommt beim Halten keiner mehr ins Haus, wähle bei dieser Frage unter
  *Erweiterte Einstellungen* die Antwort *Ja*.

## [2.1.0b1] – 2026-12-29

Vorabversion zum Testen. Läuft sie ruhig, folgt die fertige Version 2.1.0.

### Neu
- **Sehen, was das Halten kostet:** Beim Halten gibt die Batterie nichts ab und spart ihren Strom für später auf.
  Batterie und Wechselrichter verbrauchen dabei selbst ein paar Watt. Jetzt siehst du, wie viel dadurch ungefähr
  verloren geht: in kWh, in Prozent einer vollen Batterie und in Geld. Es steht unter *Batterieplaner → Verlauf & Plan*
  bei jedem geplanten Halten, unter *Bilanz* für jeden Monat und unter *Diagnose* für einen ganzen Tag. Deine Ersparnis
  in der Bilanz ändert sich nicht: Der Verlust war dort schon vorher abgezogen.
- **Bilanz über mehrere Jahre:** Die Bilanz zeigt, was du mit der Batterie gespart hast, bisher aber höchstens für die
  letzten 12 Monate. Jetzt siehst du alle Monate, seit du den Batterieplaner nutzt, und jedes Jahr bekommt eine eigene
  Summe. Frühere Jahre sind zugeklappt: Klicke auf die Jahreszahl, um ihre Monate zu sehen. Ganz unten steht die Summe
  aller Jahre.
- **Netzbezug begrenzen, wenn Auto und Batterie gleichzeitig laden:** Auf Wunsch gibst du an, wie viel dein Haus
  höchstens aus dem Netz ziehen soll, zum Beispiel 7 kW. Wird es mehr, lädt die Batterie langsamer oder macht Pause
  und holt das möglichst in anderen günstigen Stunden nach. Den passenden Wert für dein Haus nennt dir ein Elektriker.
  Du findest das Feld unter *Batterieplaner → Geräte → Stromzähler → Erweiterte Einstellungen → Höchster Netzbezug
  (ganzes Haus)*. Gebremst wird nur das Laden der Batterie aus dem Netz, nicht das Auto oder andere Geräte. Die Grenze
  ersetzt also keine Sicherung. Lässt du das Feld leer, bleibt alles wie bisher. Auch eine Grenze für jede der drei
  Stromleitungen im Haus (Phasen) ist möglich, siehe [Netzbezug
  begrenzen](https://github.com/xaxix/smart-battery-planner/blob/main/docs/de/devices.md#netzbezug-begrenzen).
- **Schneller Hilfe im Forum:** Klappt etwas nicht, klicke auf *Batterieplaner → Diagnose → Kurzbericht erstellen* und
  dann auf *Kopieren*. Den Text fügst du in deinen Beitrag im Forum ein. Darin stehen unter anderem Version, Art deiner
  Anlage und aktuelle Warnungen, aber keine Namen deiner Sensoren und Geräte. Er ist auf Englisch, damit ihn im Forum
  alle verstehen.

### Geändert
- **Vergangene Jahre bleiben stehen:** Änderst du eine Einstellung, zum Beispiel weil du eine größere Batterie hast,
  rechnet der Batterieplaner in der Bilanz nur noch das laufende Jahr neu, und zwar alle Monate seit Januar. Willst du
  auch frühere Jahre neu rechnen, klicke in der Seitenleiste auf *Batterieplaner → Bilanz* und dort unten auf *Bilanz
  neu berechnen*.
- **Bilanz übersichtlicher:** Der Kasten „Was bringt die Batterie?“ zeigt zuerst nur, wie viel du gespart hast. Klicke
  ihn an, um zu sehen, was dein Strom ohne Batterie oder ohne Planung gekostet hätte. Dein Browser merkt sich, ob er
  auf- oder zugeklappt war.

### Behoben
- **Sonnenstrom-Vorhersage falsch, wenn du einen Faktor eingetragen hast:** Gilt die Vorhersage für alle deine
  Solarmodule, es hängt aber nur ein Teil davon an der Batterie, kannst du sie mit dem *Faktor PV-Prognose* verkleinern.
  Dieser Faktor konnte doppelt zählen. Beispiel: Du hast 0,5 eingetragen, also die Hälfte. Der Batterieplaner merkte
  beim Vergleich mit der gemessenen Erzeugung selbst, dass nur die Hälfte ankommt, und halbierte noch einmal. Jetzt
  zählt der Faktor nur einmal, und das bisher Gelernte wird umgerechnet. Du musst nichts tun. Steht der Faktor auf 1,
  betrifft dich das nicht.

## [2.0.0] – 2026-12-29

Die Einrichtung ist einfacher geworden, und du siehst auf einen Blick, was in deinem Haus läuft und geplant ist.

**Vor dem Update:** Lege ein Backup an (*Einstellungen → System → Backups*). Deine Einstellungen, die Ersparnis und
alles Gelernte bleiben erhalten. Einzige Ausnahme: Kommt deine Solarvorhersage von Forecast.Solar, lernt der Planer die
Anpassung an deine Anlage neu (siehe *Behoben*).

**Nach dem Neustart:** Öffne in der Seitenleiste *Batterieplaner → Geräte*. Dort sollten Batterie, Wechselrichter,
PV-Anlage und Stromzähler mit den richtigen Sensoren stehen. Schau bei der Batterie auch nach den beiden
Energie-Sensoren, siehe *Keine falschen Sensoren mehr* unter *Behoben*. Siehst du noch alte Karten, lade die Seite neu
oder schließe die App ganz und öffne sie wieder.

**Doch lieber zurück?** Öffne in HACS „Smart Battery Planner“, wähle im Menü ⋮ *Erneut herunterladen* und dort die
Version 1.6.4. Starte danach Home Assistant neu. Deine Einstellungen bleiben dabei erhalten; das Backup brauchst du
nur, falls etwas schiefgeht.

### Neu
- **Deine Anlage in Geräten statt in langen Listen:** Batterie, Wechselrichter, PV-Anlage und Stromzähler stehen jetzt
  einzeln unter *Batterieplaner → Geräte*, so wie Waschmaschine und Wärmepumpe. Klicke ein Gerät an, um es zu ändern.
- **Mehrere Wechselrichter und PV-Anlagen:** Jede PV-Anlage bekommt ihre eigene Vorhersage, zum Beispiel Dach und
  Garage. Der Planer steuert weiterhin nur deinen bisherigen Wechselrichter. Den Strom der anderen berücksichtigt er,
  wenn er deinen Hausverbrauch ausrechnet.
- **Karte „Geplante Geräte“:** Sie zeigt, wann Spülmaschine, Waschmaschine und Trockner laufen und wann das Auto lädt,
  zum Beispiel „noch 1:15 h, fertig 15:45“, dazu Verbrauch und ungefähre Kosten. Du bestimmst Auswahl, Reihenfolge und
  Schriftgröße. Auf Wunsch verschwindet die Karte, solange nichts läuft oder geplant ist. Du findest sie im Dashboard
  unter *Karte hinzufügen*.
- **Einzelne Geräte im Energiefluss:** Die Karte „Energiefluss“ zeigt auf Wunsch jede PV-Anlage einzeln, dazu
  Wärmepumpe, Wallbox und laufende Haushaltsgeräte. Klicke dafür auf *Dashboard bearbeiten*, bei der Karte auf
  *Bearbeiten* und schalte „Einzelne Geräte anzeigen“ ein.
- **Auf einen Blick sehen, welche Version läuft:** Sie steht unter *Batterieplaner → Diagnose* ganz oben. Zeigt dein
  Browser nach einem Update noch Teile der alten Version, erscheint dort ein Hinweis.

### Geändert
- **Kürzere Einrichtung, weniger Felder:** Du gibst an, wie deine Batterie angeschlossen ist, und prüfst dann, was der
  Planer gefunden hat. Du siehst nur noch, was zu deiner Anlage und deinem Stromtarif passt. Alles Seltene steht unter
  „Erweiterte Einstellungen“. Deine bisherigen Werte sind noch da.
- **Einspeisevergütung leichter zu finden:** Bekommst du Geld für Solarstrom, den du ins Netz abgibst, trage den Betrag
  je kWh unter *Batterieplaner → Einstellungen → Strompreis* ein, zum Beispiel 8 ct. Das Feld gab es schon, es war aber
  unter „Erweiterte Einstellungen“ versteckt. Steht dort 0, behandelt der Planer deinen Solarstrom als kostenlos. Für
  Anlagen ohne Vergütung ist das richtig, sonst zeigt er eine zu hohe Ersparnis.
- **Verständlichere Texte:** Seitenleiste, Einrichtung, Hilfetexte und Hinweise sind in einfachen Worten neu
  geschrieben. Die Kachel *Modus* erklärt jetzt, was der gewählte Modus tut.
- **Neuer Name in der Bilanz:** Unter *Batterieplaner → Bilanz* siehst du zum Vergleich, was eine Batterie sparen würde,
  die einfach nach der Uhr lädt. Dieser Vergleich hieß „Feste Regel“ und heißt jetzt „Einfache Zeitschaltung“. An der
  Rechnung ändert sich nichts.
- **Keine unnötige Warnung nach einem Neustart:** Manche Geräte, z. B. von EcoFlow, brauchen bis zu einer Stunde, bis
  alle Werte da sind. Die Diagnose zeigt so lange nur einen Hinweis.

### Behoben
- **Solarstrom mit Forecast.Solar wieder zur richtigen Uhrzeit:** Das betrifft dich nur, wenn deine Solarvorhersage von
  Forecast.Solar kommt, einem Dienst, der den Ertrag deiner Solarmodule schätzt. Seit Home Assistant 2026.11 rechnete
  der Planer ihn eine Stunde zu früh ein, zum Beispiel den Ertrag von 12 bis 13 Uhr schon ab 11 Uhr. Das stimmt jetzt
  wieder. Der Planer vergleicht die Vorhersage laufend mit deinem echten Ertrag und passt sie an deine
  Anlage an. Weil auch dieser Vergleich verschoben war, beginnt er einmal von vorn. Das dauert etwa sieben Tage. Bis
  dahin plant er mit der Vorhersage ohne diese Anpassung. Du musst nichts tun.
- **Ein Waschgang zählt auch, wenn er während eines Neustarts von Home Assistant endet:** Bisher fehlte er in den
  gelernten Werten, und der Trockner, den du bei der Waschmaschine unter „Danach läuft“ ausgewählt hast, wurde nicht
  eingeplant. Das klappt, solange der Neustart höchstens rund 10 Minuten dauert.
- **Keine falschen Sensoren mehr beim Anlegen einer Batterie:** Der Batterieplaner konnte für die geladene und die
  entladene Energie den Sensor eines E-Bikes oder einen seiner eigenen vorschlagen. Dann stimmten die Ersparnis und die
  Kosten der gespeicherten Energie nicht. Hast du deine Batterie schon angelegt, klicke in der Seitenleiste auf
  *Batterieplaner* und öffne *Geräte → Batterie → Erweiterte Einstellungen*. Bei „Batterie geladene Energie“ und
  „Batterie entladene Energie“ müssen Sensoren deiner Batterie oder deines Wechselrichters stehen. Steht dort etwas
  anderes, wähle die richtigen aus oder leere die Felder, und speichere. Nur wenn du etwas geändert hast, setze danach
  unter *Batterieplaner → Diagnose* die Ersparnis zurück. Sie zählt dann wieder ab 0.
- **Der Wirkungsgrad wird bei Hybrid-Wechselrichtern auch bei Sonne gemessen:** Das betrifft dich nur, wenn Solarmodule
  und Batterie am selben Wechselrichter hängen. Der Wirkungsgrad sagt, wie viel vom geladenen Strom wieder herauskommt.
  Damit rechnet der Planer aus, ob sich Laden lohnt. Bisher verwarf er jede Messung mit nennenswerter Sonne, manche
  Anlagen bekamen deshalb nie einen gemessenen Wert. Unter *Batterieplaner → Geräte → Wechselrichter → Erweiterte
  Einstellungen* muss dafür bei „Batterieleistung“ der Sensor stehen, der zeigt, mit wie viel Watt die Batterie gerade
  lädt oder Strom abgibt.
- **Die Diagnose meldet, wenn ein Sensor eines Haushaltsgeräts nicht mehr da ist:** Benennst du in Home Assistant zum
  Beispiel den Sensor um, der den Status deiner Waschmaschine zeigt, erkennt der Batterieplaner nicht mehr, wann sie
  läuft. Unter *Batterieplaner → Diagnose* stand bisher trotzdem, alle Sensoren seien in Ordnung. Jetzt steht dort,
  welcher Sensor fehlt und wo du ihn neu auswählst.
- **Falscher Tipp, wenn sich die Batterie nicht mehr meldet:** Die Diagnose empfahl einen minimalen Ladestand von 5 %.
  Manche Batterien, z. B. EcoFlow Delta, melden sich aber erst wieder, wenn sie ganz leer waren. Hast du so eine
  Batterie, stelle den „Minimalen Ladestand“ unter *Batterieplaner → Geräte → Batterie → Erweiterte Einstellungen* auf
  0 %. Sonst musst du nichts tun.
- **Gleiche Preisangabe in allen Karten:** „Energiefluss“ konnte denselben Preis „günstig“ nennen, den „Günstige
  Zeiten“ als „mittel“ anzeigte.
- **Beträge mit Komma:** Die Seitenleiste schreibt auf Deutsch jetzt überall „1,15 €“ statt „1.15 €“.
- **Diagnose-Datei ohne Anschrift:** Diese Datei kannst du bei Problemen herunterladen und mitschicken. Bei Tibber kann
  der Name des Strompreis-Sensors deine Anschrift enthalten. Er wird in der Datei jetzt geschwärzt.

## [2.0.0b9] – 2026-12-28

Vorabversion zum Testen. Läuft sie ruhig, folgt die fertige Version 2.0.0.

### Geändert
- **Zahlen mit Komma:** Die Seitenleiste schreibt auf Deutsch jetzt überall „1,15 €“ statt „1.15 €“.

### Behoben
- **Solarstrom mit Forecast.Solar wieder zur richtigen Uhrzeit:** Das betrifft dich nur, wenn deine Solarvorhersage von
  Forecast.Solar kommt, einem Dienst, der den Ertrag deiner Solarmodule schätzt. Seit Home Assistant 2026.11 rechnete
  der Planer ihn eine Stunde zu früh ein, zum Beispiel den Ertrag von 12 bis 13 Uhr schon ab 11 Uhr. Das stimmt jetzt
  wieder. Der Planer vergleicht die Vorhersage laufend mit deinem echten Ertrag und passt sie an deine
  Anlage an. Weil auch dieser Vergleich verschoben war, beginnt er einmal von vorn. Das dauert etwa sieben Tage. Bis
  dahin plant er mit der Vorhersage ohne diese Anpassung. Du musst nichts tun.
- **Hybrid-Wechselrichter richtig erkannt:** Ein Hybrid-Wechselrichter steuert Solarmodule und Batterie in einem Gerät.
  Beim Umstieg von Version 1 trug der Planer manchmal ein, dass die Batterie über ein eigenes Ladegerät lädt. Dadurch
  fragte er nach Angaben, die es bei deiner Anlage nicht gibt. Das korrigiert er jetzt von selbst. Hast du so einen
  Wechselrichter? Dann sieh nach dem Update unter *Batterieplaner → Geräte → Batterie* nach: Bei „Wie wird die Batterie
  aus dem Netz geladen?“ muss „Über den Hybrid-Wechselrichter“ stehen. Wenn nicht, stelle es dort um.

## [2.0.0b8] – 2026-12-27

Vorabversion zum Testen.

### Neu
- **Auf einen Blick sehen, welche Version läuft:** Sie steht jetzt in der Seitenleiste unter *Batterieplaner → Diagnose*
  ganz oben. Praktisch, wenn du im Forum um Hilfe bittest.
- **Hinweis auf eine veraltete Ansicht:** Zeigt dein Browser oder die App nach einem Update noch Teile der alten
  Version, zum Beispiel alte Karten auf dem Dashboard, erscheint dort ein Hinweis mit dem Knopf *Seite neu laden*.
- **Restdauer auch beim Laden des Autos:** Die Karte „Geplante Geräte“ zeigt jetzt zum Beispiel „noch 1:15 h, fertig
  15:45“. Blaue Balken zeigen immer, wann ein Gerät läuft oder lädt, passend zu den Uhrzeiten oben auf der Karte.
  Grüne Balken zeigen, wie weit ein laufendes Gerät ist.

### Geändert
- **Keine unnötige Warnung nach einem Neustart:** Nach einem Neustart von Home Assistant dauert es bei manchen
  Geräten, z. B. von EcoFlow, bis zu einer Stunde, bis alle Werte da sind. Die Diagnose zeigt so lange den Hinweis,
  dass der Wert noch kommt. Fehlt er danach immer noch, erscheint wie bisher die Warnung „ist gerade nicht verfügbar“.

## [2.0.0b7] – 2026-12-25

Vorabversion zum Testen.

### Neu
- **Karte „Geplante Geräte“ nur zeigen, wenn sie gebraucht wird:** Mit der neuen Option *Karte ausblenden, wenn nichts
  läuft oder geplant ist* verschwindet sie von selbst und kommt wieder, sobald ein Gerät läuft oder eingeplant ist.
  Hast du in der Karte Geräte ausgewählt, zählen nur diese.
- **Schriftgröße der Karte „Geplante Geräte“ einstellen:** wie bei der Karte „Günstige Zeiten“, zum Beispiel 140 % für
  ein Tablet an der Wand.

### Geändert
- **Fortschritt auf einen Blick:** Läuft ein Gerät, zeigt sein Balken in der Karte „Geplante Geräte“ jetzt, wie weit
  das Programm ist, zum Beispiel „läuft · 64 %“. Bei geplanten Geräten zeigt der Balken wie bisher, wann sie laufen.
- **Geräte leichter sortieren:** Klicke auf *Dashboard bearbeiten* und bei der Karte „Geplante Geräte“ auf
  *Bearbeiten*. Dort hakst du die gewünschten Geräte an und schiebst sie mit Pfeilen nach oben oder unten, auch am
  Handy. Die Karte zeigt dann nur die angehakten Geräte. Siehst du nach dem Update noch die alte Karte, lade die Seite
  neu oder schließe die App ganz und öffne sie wieder.
- **Verständlichere Texte:** Seitenleiste, Einrichtung, Hilfetexte und Hinweise sind in einfachen Worten neu
  geschrieben. Ein Beispiel: Statt „Energie wird aufgehoben“ steht jetzt „Halten: Der Strom bleibt in der Batterie, weil
  er später mehr wert ist“.
- **Die Kachel „Modus“ erklärt, was der gewählte Modus tut:** Unter der Auswahl in der Seitenleiste (*Batterieplaner →
  Übersicht*) steht zum Beispiel bei „Jetzt laden“, dass du danach selbst wieder umstellen musst.
- **Neuer Name in der Bilanz:** Die „Feste Regel“ heißt jetzt „Einfache Zeitschaltung“. Mit ihr vergleicht die Bilanz
  die Planung: Was hätte es gekostet, immer nur in den billigsten Stunden des Tages zu laden? An der Rechnung ändert
  sich nichts.

### Behoben
- **Ein Waschgang wird auch erkannt, wenn er während eines Neustarts von Home Assistant endet:** Bisher fehlte er dann
  in den gelernten Werten für Verbrauch und Dauer. War in den Einstellungen der Waschmaschine unter „Danach läuft“ der
  Trockner eingetragen, wurde auch der nicht eingeplant. Jetzt zählt der Waschgang mit, solange der Neustart höchstens
  rund 10 Minuten dauert. Das gilt genauso für Geschirrspüler und Trockner.
- **Falscher Tipp, wenn sich die Batterie nicht mehr meldet:** Die Diagnose empfahl einen minimalen Ladestand von 5 %.
  Manche Batterien, z. B. EcoFlow Delta, melden sich aber erst wieder, wenn sie ganz leer waren und neu starten. Mit 5
  % werden sie nie ganz leer und melden sich deshalb nicht zurück. Nur wenn du so eine Batterie hast und wegen des
  Tipps 5 % eingestellt hast, stelle den Wert unter *Batterieplaner → Geräte → Batterie* wieder auf 0 %. Sonst musst
  du nichts tun.

## [2.0.0b6] – 2026-12-25

Vorabversion zum Testen. Enthält zusätzlich zu 2.0.0b5 die Korrekturen aus 1.6.4.

### Geändert
- **Reihenfolge der Geräte selbst bestimmen:** Die Karte „Geplante Geräte“ zeigt ausgewählte Geräte jetzt in der
  Reihenfolge deiner Auswahl. Im Karteneditor änderst du sie durch Ziehen. Ohne Auswahl bleibt es bei der zeitlichen
  Reihenfolge.

### Behoben
- **Geplantes Laden des Autos nicht mehr viel zu hoch:** Bei einem kurzen Ladeplan aus evcc zählte die ganze Energie
  bis zum Ladelimit, zum Beispiel 60 kWh für 8 Minuten. Jetzt zählt nur noch, was in die geplante Ladezeit passt, bei
  11 kW also rund 1,5 kWh. Das gilt auch, wenn das Laden schon läuft. Die Ladeleistung der Wallbox lernt der Planer
  dafür neu: Bis zum nächsten Laden rechnet er mit höchstens 11 kW.
- **Kein falscher Hinweis mehr zum Ladezähler:** Unter *Batterieplaner → Diagnose* stand, der Zähler für die geladene
  Energie habe sich nicht verändert, obwohl die Batterie nur entladen hatte. Jetzt prüft die Diagnose beim Laden den
  Ladezähler und beim Entladen den Entladezähler. Ersparnis und gespeicherte Energie waren davon nicht betroffen.

## [2.0.0b5] – 2026-12-24

Vorabversion zum Testen. Enthält zusätzlich zu 2.0.0b4 die Korrektur aus 1.6.3.

### Behoben
- **Ersparnis zählt weiter, wenn die Batterie offline ist:** Meldete die Batterie keine Energiewerte, zum Beispiel weil
  ihre Cloud ausgefallen war, blieben „Aus Netz geladen“, „Entladen“ und die Ersparnis stehen. Misst eine Steckdose
  oder ein eigener Zähler das Laden, rechnet der Planer jetzt damit weiter, beim Entladen mit dem Ladestand. Ist die
  Batterie wieder erreichbar, gleicht er beides ab und zählt nichts doppelt.

## [2.0.0b4] – 2026-12-24

Vorabversion zum Testen. Enthält zusätzlich zu 2.0.0b3 die Korrektur aus 1.6.2.

### Geändert
- **Weitere PV-Anlagen und Wechselrichter haben eigene Namen:** Eine zweite PV-Anlage heißt jetzt zum Beispiel
  „PV-Anlage 2“, wenn du nichts anderes eingibst.

### Behoben
- **Einstellungen bleiben nach einem Ausflug zu 1.6 erhalten:** Wer von der Beta auf 1.6 zurückging, dort die übrig
  gebliebenen Zeilen für Batterie oder Wechselrichter löschte und später wieder 2.0 installierte, verlor diese
  Einstellungen, und der Planer startete nicht. Jetzt legt 2.0 die Geräte wieder an.
- **Gleiche Preisangabe in allen Karten:** „Energiefluss“ konnte denselben Preis „günstig“ nennen, den „Günstige
  Zeiten“ als „mittel“ anzeigte. Beide vergleichen den Preis jetzt auf dieselbe Weise mit den nächsten 24 Stunden.
- **Hybrid-Wechselrichter lädt beim Halten nicht mehr aus dem Netz:** Für „Halten“ konnte die Einrichtung eine Option
  wie „Force Charge“ vorschlagen. Damit lädt der Wechselrichter aus dem Netz, statt die Ladung zu halten. Jetzt wird
  eine passende Option wie „Standby“ oder „Backup“ vorgeschlagen. Gibt es keine, bleibt das Feld leer, und der
  Planer schaltet nach dem Laden zurück auf die Option für „Entladen“. **Bitte prüfen:** Wählst du den Betriebsmodus
  deines Wechselrichters über den Planer, sieh nach, was bei „Option für: Halten“ steht. Gespeicherte Angaben ändert
  das Update nicht.

## [2.0.0b3] – 2026-12-23

Vorabversion zum Testen. Enthält zusätzlich zu 2.0.0b2 die Korrektur aus 1.6.1.

### Neu
- **Karte „Geplante Geräte“:** Sie zeigt auf einen Blick, wann Spülmaschine, Waschmaschine und Trockner laufen und wann
  das Auto lädt, zum Beispiel „Geschirrspüler, startet morgen 01:30, fertig 06:09“, mit Verbrauch und ungefähren
  Kosten. Das farbige Preisband darüber zeigt, ob das in die günstige Zeit fällt. Du findest sie im Dashboard unter
  *Karte hinzufügen*.

### Geändert
- **Seite „Geräte“ einheitlich und kompakter:** Haushaltsgeräte, deine Anlage und Großverbraucher sehen jetzt gleich aus
  und stehen in dieser Reihenfolge. Rechts siehst du sofort, was los ist, zum Beispiel „startet 01:30“ oder die
  aktuelle Leistung. Programme, Verbrauch und „Danach läuft“ erscheinen, wenn du das Gerät anklickst.

### Behoben
- **Fehlende Werte auf der Seite „Geräte“:** Bei einer PV-Anlage mit mehreren Sensoren steht rechts jetzt die Summe.
  Ist die Batterie nicht erreichbar, steht dort der Ladestand, mit dem geplant wird, statt „Unbekannt“.
- **Ersparnis bei Hybrid-Wechselrichtern nicht mehr zu hoch:** Lud die Batterie außerhalb der geplanten Ladezeiten,
  zählte das immer als günstiger PV-Strom, auch wenn das Haus gleichzeitig Strom aus dem Netz bezog. Jetzt zählt nur
  noch der Überschuss als PV-Strom, den du sonst eingespeist hättest. Der Rest zählt zum aktuellen Strompreis. Das
  betrifft Anlagen ohne eigenen Zähler für das Netzladen. Bereits gezählte Beträge ändern sich nicht. Möchtest du neu
  beginnen, setze die Ersparnis unter *Batterieplaner → Diagnose* zurück.

## [2.0.0b2] – 2026-12-23

Vorabversion zum Testen. Lege vor dem Update ein Backup an. Zurück geht es, indem du im Marketplace wieder 1.6.0
installierst.

### Neu
- **Deine Anlage als Geräte:** Batterie, Wechselrichter, PV-Anlage und Stromzähler legst du jetzt einzeln an, so wie
  bisher schon Waschmaschine und Wärmepumpe. Du wählst das Gerät aus, und die passenden Sensoren werden vorgeschlagen.
  Deine bisherigen Einstellungen werden beim ersten Start automatisch übernommen. Schau danach einmal in der
  Seitenleiste unter *Geräte* nach, ob alles stimmt.
- **Mehrere Wechselrichter und PV-Anlagen:** Jede PV-Anlage bekommt ihre eigene Prognose, zum Beispiel Dach und Garage.
  Gesteuert wird der erste Wechselrichter, die anderen zählen beim Hausverbrauch mit.
- **Einzelne Geräte im Energiefluss:** Die Karte „Energiefluss“ zeigt auf Wunsch mehrere PV-Anlagen einzeln, dazu
  Wärmepumpe, Wallbox und laufende Haushaltsgeräte. Schalte dafür in der Karte „Einzelne Geräte anzeigen“ ein.

### Geändert
- **Weniger Felder:** Du siehst nur noch, was zu deiner Anlage und deiner Preisquelle passt. Alles Seltene steht unter
  „Erweiterte Einstellungen“.
- **Kürzere Ersteinrichtung:** Du gibst an, wie die Batterie angeschlossen ist, und prüfst dann die erkannten Werte.

### Behoben
- **Diagnosedatei ohne Anschrift:** Bei Tibber kann der Name des Strompreis-Sensors deine Anschrift enthalten. Er wird
  in der Diagnosedatei jetzt geschwärzt.

## [1.6.3] – 2026-12-24

### Behoben
- **Ersparnis zählt weiter, wenn die Batterie offline ist:** Meldete die Batterie keine Energiewerte, zum Beispiel weil
  ihre Cloud ausgefallen war, blieben „Aus Netz geladen“, „Entladen“ und die Ersparnis stehen. Misst eine Steckdose
  oder ein eigener Zähler das Laden, rechnet der Planer jetzt damit weiter, beim Entladen mit dem Ladestand. Ist die
  Batterie wieder erreichbar, gleicht er beides ab und zählt nichts doppelt.

## [1.6.2] – 2026-12-24

### Behoben
- **Hybrid-Wechselrichter lädt beim Halten nicht mehr aus dem Netz:** Für „Halten“ konnte die Einrichtung eine Option
  wie „Force Charge“ vorschlagen. Damit lädt der Wechselrichter aus dem Netz, statt die Ladung zu halten. Jetzt wird
  eine passende Option wie „Standby“ oder „Backup“ vorgeschlagen. Gibt es keine, bleibt das Feld leer, und der
  Planer schaltet nach dem Laden zurück auf die Option für „Entladen“. **Bitte prüfen:** Wählst du den Betriebsmodus
  deines Wechselrichters über den Planer, sieh nach, was bei „Option für: Halten“ steht. Gespeicherte Angaben ändert
  das Update nicht.

## [1.6.1] – 2026-12-23

### Behoben
- **Ersparnis bei Hybrid-Wechselrichtern nicht mehr zu hoch:** Lud die Batterie außerhalb der geplanten Ladezeiten,
  zählte das immer als günstiger PV-Strom, auch wenn das Haus gleichzeitig Strom aus dem Netz bezog. Jetzt zählt nur
  noch der Überschuss als PV-Strom, den du sonst eingespeist hättest. Der Rest zählt zum aktuellen Strompreis. Das
  betrifft Anlagen ohne eigenen Zähler für das Netzladen. Bereits gezählte Beträge ändern sich nicht. Möchtest du neu
  beginnen, setze die Ersparnis unter *Batterieplaner → Diagnose* zurück.

## [1.6.0] – 2026-12-23

### Neu
- **Wärmepumpe und Wallbox genauer einplanen:** Große Verbraucher kannst du jetzt einzeln anlegen, unter
  *Einstellungen → Geräte & Dienste → Smart Battery Planner → Großverbraucher hinzufügen*. Die Wärmepumpe wird nach
  der Außentemperatur vorhergesagt: Wird es morgen kälter, plant die Batterie mehr Verbrauch ein. Das Auto zählt
  nur, wenn es lädt oder das Laden geplant ist. Nötig ist ein Sensor für die Leistung.
- **Die Batterie entlädt nicht ins Auto:** Solange das Auto lädt, versorgt die Batterie nur das übrige Haus. Das ist
  bei jeder Wallbox voreingestellt und lässt sich dort ausschalten.
- **Zusammenspiel mit evcc:** Wählst du deinen Ladepunkt aus evcc aus, kennt der Planer auch die geplanten
  Ladezeiten. Unsere Empfehlung: evcc steuert das Auto, der Batterieplaner die Hausbatterie. Schalte dafür die
  Batteriesteuerung in evcc aus ([FAQ](FAQ.md#wie-spielen-evcc-und-der-batterieplaner-zusammen)).

### Geändert
- **Haushaltsgeräte zählen nicht mehr doppelt:** Angelegte Geräte mit Energiezähler steckten bisher auch im
  gelernten Hausverbrauch. Jetzt zählt entweder der geplante Lauf oder der übliche Verbrauch.
- **„Verlauf & Plan“ ist übersichtlicher:** Wechselt eine fast leere Batterie zwischen Halten und Entladen, ohne dass
  Strom fließt, steht dafür nur noch eine Zeile. Der Filter *Haushaltsgeräte* heißt jetzt *Geräte*, weil auch das
  Laden des Autos dort erscheint.

### Behoben
- **Kein unnötiges Nachladen bei voller Batterie:** Im Plan standen nach dem Vollladen weitere Ladezeiten, zum
  Beispiel von 07:00 bis 08:00 mit 0,01 kWh, auch bei höherem Preis. Sie glichen nur den Standby-Verlust aus. Geladen
  wird jetzt erst wieder, wenn mindestens 2 % fehlen.
- **Kein Hin und Her bei leerer Batterie:** Bei 1 % Ladestand wechselte die Batterie den ganzen Tag zwischen Halten
  und Entladen. Entladen beginnt jetzt erst ab 2 % über dem minimalen Ladestand.

## [1.5.1] – 2026-12-23

### Neu
- **Die Bilanz zeigt, wie viel Zeit verglichen wurde:** Unter dem Ergebnis steht zum Beispiel „Verglichen: 144
  von 160 Stunden“ und warum Stunden fehlen, etwa weil deine Batterie nicht erreichbar war oder ein Messwert
  stillstand. So erkennst du, wie aussagekräftig der Vergleich ist.

### Behoben
- **Bilanz zu niedrig bei Hybrid-Wechselrichtern:** Meldete ein PV-Sensor nachts durchgehend denselben kleinen
  Wert, zum Beispiel 3 W, ließ die Bilanz die ganze Nacht weg. Damit fehlte auch das günstige Laden, und die
  Batterie schien wenig zu sparen oder sogar Geld zu kosten. PV-Sensoren, die bei *Wechselrichter-Ausgangsleistung*
  und *PV-Erzeugung* eingetragen sind, schließen jetzt keine Zeiten mehr aus.

## [1.5.0] – 2026-12-23

### Neu
- **Waschen und Trocknen zusammen planen:** Trocknest du die Wäsche meistens direkt nach dem Waschen, wähle in
  der Seitenleiste unter *Geräte* bei der Waschmaschine *Danach läuft → Trockner*. Gesucht wird dann die
  Startzeit, zu der beide Läufe zusammen am günstigsten sind. Den Trockner startest du wie gewohnt selbst. Bis
  dahin steht er in *Geräte* und in *Verlauf & Plan* als „voraussichtlich“, und die Batterie rechnet ihn schon
  mit ein. Lässt du ihn aus, verschwindet er nach zwei Stunden wieder aus dem Plan.

### Geändert
- **Weniger unnötige Hinweise zur PV-Prognose:** Die Meldung „PV-Prognose weicht stark ab“ erscheint nur noch,
  wenn es um mindestens 0,3 kWh am Tag geht. Bei kleinen Anlagen kam sie im Winter auch dann, wenn an trüben
  Tagen nur wenige Wattstunden fehlten und alles richtig eingerichtet war. Den Wert änderst du bei Bedarf unter
  *Einstellungen → PV & Prognose → Erweitert → PV-Hinweis ab Abweichung pro Tag*.

## [1.4.4] – 2026-12-23

### Neu
- **Haushaltsgeräte in „Verlauf & Plan“:** Die Tabelle zeigt jetzt auch, wann Waschmaschine, Trockner und
  Geschirrspüler laufen, zum Beispiel „Geschirrspüler, 00:45 bis 05:25, Eco 50 °C, eingeplant, rund 0.90 kWh“.
  So siehst du auf einen Blick, was die Batterie währenddessen macht. Auch laufende und fertige Läufe stehen
  dort, fertige ab diesem Update. Mit dem Filter *Haushaltsgeräte* blendest du die Zeilen aus.

### Behoben
- **Miele: Nach dem Nachlegen von Wäsche wurde nicht mehr geplant:** Wurde das Gerät dafür aus- und wieder
  eingeschaltet, stand dort „nichts geplant“, und es startete erst zur spätesten Zeit. Jetzt bleibt das am
  Gerät eingestellte Zeitfenster bekannt. Nutzt du die fertige Automation für Miele, importiere sie bitte
  einmal neu (Link in der FAQ), damit sie danach wieder den günstigsten Start sucht.

## [1.4.3] – 2026-12-23

### Neu
- **Diagnose-Datei mit einem Klick:** Im Reiter *Diagnose* gibt es unten den Knopf *Diagnose-Datei
  herunterladen*. Die Datei hilft bei der Fehlersuche, zum Beispiel wenn du im Forum eine Frage stellst. Neu
  darin sind die Bilanz und die gemessene Energie je Sensor. Sie enthält auch die Namen deiner Sensoren und
  deinen typischen Verbrauch, schick sie deshalb am besten als private Nachricht.
- **Hinweis bei falsch zugeordneten Sensoren:** Hast du einen Hybrid-Wechselrichter mit eingetragener
  *Batterieleistung*, warnt die *Diagnose* jetzt, wenn Laden oder Entladen doppelt gezählt wird oder PV-Leistung
  in einem der Felder fehlt. Solche Fehler verfälschen Bilanz und gelernten Verbrauch.

## [1.4.2] – 2026-12-22

### Neu
- **Startvorwahl am Gerät wird erkannt:** Stellst du bei einem Home-Connect-Gerät den Start am Gerät oder in
  der App ein, zeigt der Reiter *Geräte* jetzt die Startzeit statt „nichts geplant“, zum Beispiel „00:45“.
  Die Batterie rechnet den Lauf mit ein. Einstellen musst du dafür nichts.
- **Miele SmartStart mit Zeitfenster:** Wartet das Gerät auf den Start, steht dort zum Beispiel „spätestens
  18:00“. Sobald eine Automation einen günstigeren Start eingeplant hat, erscheint dieser.

### Behoben
- **Abgebrochener Start blieb im Plan:** Brichst du die Startvorwahl am Gerät ab, rechnet die Batterie den Lauf
  jetzt sofort nicht mehr ein. Bisher blieb er bis 30 Minuten nach der geplanten Zeit stehen.
- **Kurzer Verbindungsabbruch beendete den Lauf bei Miele:** Meldete das Gerät zwischendurch „nicht verbunden“,
  galt der Lauf als fertig, und die Integration lernte eine zu kurze Dauer. Jetzt läuft er weiter.

## [1.4.1] – 2026-12-22

### Neu
- **Deine Haushaltsgeräte auf einen Blick:** Die Seite *Batterieplaner* hat einen neuen Reiter *Geräte*. Er
  zeigt je Gerät den Status, den geplanten Start und was der nächste Lauf voraussichtlich braucht, zum
  Beispiel „0.92 kWh · 4 h 43 min“. Darunter steht, was die Integration je Programm gelernt hat.
- **Geräte leichter anlegen und starten lassen:** *Gerät hinzufügen* führt vom Reiter direkt zur Seite der
  Integration. Dazu gibt es Links zu fertigen Automationen (Blueprints) für Miele, Home Connect und andere
  Geräte.

## [1.4.0] – 2026-12-22

### Neu
- **Günstigste Startzeit für Waschmaschine, Trockner und Geschirrspüler:** Mit *Gerät hinzufügen* (auf der
  Seite der Integration) legst du deine Haushaltsgeräte an. Die neue Aktion *Beste Startzeit* sagt deiner
  Automation, wann ein Lauf am wenigsten kostet – Strompreise, Sonne und Batterie zusammen gerechnet, auf
  Wunsch mit spätestem Start oder Ende. Beispiele für Miele und Home Connect stehen in der FAQ.
- **Der Batterieplan kennt deine Geräte:** Läuft ein Gerät oder ist sein Start eingeplant, rechnet die
  Batterie seinen Verbrauch mit ein.
- **Verbrauch und Dauer lernt die Integration selbst:** je Programm, mit jedem Lauf – wenn das Gerät oder
  seine Mess-Steckdose den Energieverbrauch meldet. Sonst gilt der Wert, den du einträgst.

Wer keine Geräte anlegt, für den ändert sich nichts.

## [1.3.20] – 2026-12-22

### Geändert
- **Ladeleistung als eigene Spalte im Reiter „Verlauf & Plan“:** Statt in Klammern hinter „Aus Netz
  geladen“ steht die mittlere Ladeleistung jetzt in einer eigenen Spalte *Ladeleistung* – mit Überschrift
  und sortierbar. Mit dem Knopf *Ladeleistung zeigen* lässt sie sich ausblenden; der Browser merkt sich
  die Wahl.

## [1.3.19] – 2026-12-22

### Behoben
- **„Einmal vollständig laden“ hörte nach kurzer Zeit auf:** Mit steigendem Ladestand suchte die
  Integration das günstigste Zeitfenster immer wieder neu – lag dann ein kürzeres, etwas billigeres
  Fenster später in der Nacht, hielt sie das alte für beendet und schaltete zurück auf „Automatisch“
  (z. B. nach 30 Minuten bei 18 %). Jetzt bleibt das begonnene Fenster bestehen, bis die Batterie voll
  ist oder es endet.

### Neu
- **Ladeleistung im Reiter „Verlauf & Plan“:** Hinter „Aus Netz geladen“ steht bei Lade-Abschnitten jetzt
  die mittlere Ladeleistung, z. B. „0.64 kWh (0.85 kW)“ – für vergangene Abschnitte gemessen, für
  geplante aus dem Plan. So fällt sofort auf, wenn die Batterie langsamer lädt als eingestellt.

### Geändert
- **Diagnose erklärt, wenn der Eigenverbrauch das Laden unrentabel macht:** Bei kleinen
  Preisunterschieden meldete die *Diagnose* „Laden könnte sich lohnen, ist aber nicht geplant“, obwohl
  die Planung richtig entschied. Jetzt rechnet sie den gemessenen Eigenverbrauch der Batterie mit ein und
  sagt zum Beispiel: Laden würde rund 2 ct sparen, der Eigenverbrauch bis zum Abend kostet etwa 5 ct.
- **„Kosten gespeicherte Energie“ mit Verlusten und Verschleiß:** Bisher zeigte der Wert den Preis beim
  Laden, also z. B. 34,6 ct – entnehmen kostet aber mehr. Jetzt zeigen Sensor, Kartenlinie, Verlauf und
  Diagnose, was eine kWh **aus** der Batterie kostet: bei 85 % Wirkungsgrad und 1 ct Verschleiß rund
  41,7 ct. Liegt der Strompreis darüber, spart Entladen. Der Verlauf des Sensors springt dabei einmal auf
  das neue Niveau; die Ersparnis selbst rechnet wie bisher.

## [1.3.18] – 2026-12-19

### Behoben
- **Batterie entlud nach einem Neustart stundenlang, obwohl der Plan „Halten“ zeigte:** Nach einem
  Neustart von Home Assistant zeigen Cloud-Geräte wie der EcoFlow PowerStream ihre Entladeleistung oft
  als „unbekannt“, bis sie sich ändert – und die Integration hat solche Einstellungen bisher nicht
  angefasst. Das Gerät speiste so mit dem alten Wert weiter (z. B. 212 W über 13 Stunden). Jetzt schreibt
  die Integration den Sollwert auch bei „unbekannt“ (höchstens alle 5 Minuten), bis das Gerät antwortet.

## [1.3.17] – 2026-12-18

### Geändert
- **Bilanz öffnet schneller – und bleibt schnell:** Abgeschlossene Monate rechnet die Integration nur noch
  einmal und merkt sich das Ergebnis, auch über Neustarts hinweg. Beim Öffnen wird nur der laufende Monat
  neu gerechnet, so wird die Bilanz mit der Zeit nicht langsamer. Ändern sich Einstellungen, die die
  Bilanz beeinflussen, rechnet sie alles neu; nach korrigierten alten Werten hilft der neue Knopf
  **„Bilanz neu berechnen“** unter der Tabelle.

## [1.3.16] – 2026-12-18

### Geändert
- **Fairerer Vergleich in der Bilanz:** Jede kWh, die eine Batterie abgibt, kostet jetzt in allen
  Varianten den *Mindest-Preisvorteil* als Verschleiß – die feste Regel, die jeden Tag voll lädt und
  entlädt, steht so nicht mehr besser da, als sie ist. Stunden, in denen deine Batterie nicht erreichbar
  war, werden nicht mehr verglichen (die nachgerechneten Batterien hätten dort voll mitgespielt); wie
  viele es waren, steht unter den Balken.

## [1.3.15] – 2026-12-17

### Geändert
- **Eigenverbrauch der Batterie wird getrennt gemessen – realistischerer Wirkungsgrad:** Batterie und
  Wechselrichter ziehen auch im Leerlauf ein paar Watt. Bisher zählte das zum Wirkungsgrad, der dadurch
  vor allem im Winter sehr niedrig ausfiel (z. B. unter 70 %), und die Planung lud zu zurückhaltend.
  Jetzt misst die Integration diesen Eigenverbrauch, während die Batterie weder lädt noch einspeist,
  plant ihn als festen Verbrauch ein und lässt ihn beim Wirkungsgrad außen vor. Den Wert siehst du in der
  *Diagnose* unter *Wirkungsgrad*. Tipp: Sobald er dort erscheint, unter *Diagnose* den Wirkungsgrad neu
  messen – ältere Messungen enthalten den Eigenverbrauch noch.

## [1.3.14] – 2026-12-17

### Neu
- **Bilanz: Vergleich mit einer festen Preis-Regel:** Der Reiter *Bilanz* zeigt zusätzlich, was eine
  typische Automation gekostet hätte – in den günstigsten 10 % jedes Tages laden (so weit, wie der
  Sonnenstrom die Batterie nicht füllt), in den günstigsten 30 % nicht entladen. Darunter steht, um
  wie viel die Planung günstiger oder teurer war.
- **Hybrid-Wechselrichter: Batterieleistung direkt eintragen:** Neues Feld *Batterieleistung
  (Hybrid-Wechselrichter)* unter *Messung & Prognose → Erweitert* – für Systeme wie Sungrow, deren
  Batterie nicht in der Wechselrichter-Ausgangsleistung steckt. Die Karte „Energiefluss“ zeigt dann auch
  das Entladen, und Hausverbrauch, Ladestand-Schätzung und Bilanz rechnen die Batterie mit ein. Zählt der
  Sensor beim Laden positiv, *Batterieleistung negativ beim Entladen* einschalten.

### Behoben
- **Bilanz zeigte nach einem Geräte- oder WLAN-Ausfall falsche Kosten:** Blieb ein Messwert hängen
  (z. B. Netzbezug 2,4 kW über Stunden, weil Home Assistant den letzten Wert behalten hat), rechnete die
  Bilanz mit diesem Wert – die Batterie konnte so „Verlust“ zeigen. Solche Zeiten bleiben jetzt außen
  vor.

## [1.3.13] – 2026-12-16

### Geändert
- **„Ladestand (Planung)“ springt nicht mehr zwischen zwei Sensoren hin und her:** Ist ein zweiter
  Ladestand-Sensor eingetragen, gilt jetzt immer der erste, solange er in den letzten 30 Minuten einen
  Wert gemeldet hat. Der zweite springt nur noch ein, wenn der erste schweigt – etwa wenn die Batterie
  keine Cloud-Verbindung hat. Bisher wurde der jeweils zuletzt geänderte Wert genommen, sodass die
  Quelle beim Entladen alle paar Minuten wechselte.

## [1.3.12] – 2026-12-14

### Behoben
- **Sicherere Farben in der Karte „Batterieplan“:** Eigene Farben werden jetzt geprüft – nur echte
  Farbangaben (z. B. `#ff8800`, `red`, `rgb(…)`) werden übernommen, alles andere wird ignoriert.
- **Diagnose-Download ohne persönliche Angaben:** Tibber-Zuhause (oft eine Adresse) sowie die Entitäten
  für Anwesenheit und Rückkehr werden im heruntergeladenen Diagnose-Bericht geschwärzt.

## [1.3.11] – 2026-12-13

### Neu
- **Hinweis, wenn die Batterie nicht tut, was geplant ist:** Soll die Batterie laden, an der Steckdose
  fließt aber seit 10 Minuten kein Strom – oder soll sie halten, gibt aber Strom ab –, erscheint ein
  Hinweis unter *Einstellungen → Reparaturen* und in der *Diagnose*. Er verschwindet von selbst, sobald
  es wieder passt.
- **Geräte-Integration nicht geladen? Mit einem Klick neu laden:** Kommt die Integration deiner
  Batterie nach einem Neustart von Home Assistant nicht hoch (z. B. EcoFlow Cloud, wenn die Anmeldung zu
  lange dauert), meldet Smart Battery Planner das unter *Reparaturen*. Mit *Beheben* wird sie neu
  geladen.
- **Hinweis bei Steuerung, die dauerhaft scheitert:** Lässt sich eine Entität 20 Minuten lang nicht
  steuern, steht unter *Reparaturen*, welche es ist.

### Geändert
- **Nach einem Ausfall sofort wieder richtig eingestellt:** Ist die Batterie oder der Wechselrichter
  wieder erreichbar, stellt die Integration Schalter, Leistungen und Modus sofort wieder so ein, wie es
  der Plan vorsieht – nicht erst bei der nächsten Neuplanung. Verstellt jemand einen Schalter oder den
  Modus z. B. in der App, wird er ebenfalls gleich zurückgestellt.

## [1.3.10] – 2026-12-13

### Geändert
- **Die Batterie lädt auch nach einem Verbindungsabbruch mit voller Leistung:** Schaltet ein Schalter
  (z. B. die Steckdose vor dem Ladegerät) das Laden ein und aus, bleibt die *Ladeleistung* jetzt immer
  auf dem eingestellten Maximum. Bisher wurde sie außerhalb des Ladens auf das Minimum gesetzt – war
  die Batterie dann offline, lud sie nur damit (bei EcoFlow 200 W). Ändert sich die Ladeleistung
  anderswo (z. B. in der App) oder ist das Gerät wieder erreichbar, stellt die Integration sie sofort
  wieder ein.

### Behoben
- **Laden reichte nicht, wenn die Batterie offline war:** War die Batterie nicht erreichbar (z. B. EcoFlow
  ohne WLAN), ließ sich ihre Ladeleistung nicht einstellen, und sie lud nur mit ihrer zuletzt gespeicherten
  Leistung – oft 200 W statt 2400 W. Der Plan rechnete trotzdem mit voller Leistung und wählte ein zu
  kurzes Zeitfenster. Jetzt misst die Integration die tatsächliche Ladeleistung an der Steckdose, plant
  damit und lädt entsprechend länger; die *Diagnose* weist darauf hin
  ([FAQ](FAQ.md#die-batterie-lädt-viel-langsamer-als-eingestellt)).

## [1.3.9] – 2026-12-13

### Geändert
- **Zustände für lange Abwesenheit zum Auswählen:** Statt den Zustand von Hand einzutippen, wählst du
  ihn jetzt aus den Zuständen deines Anwesenheits-Helfers aus – z. B. „lange Abwesenheit“ aus
  „Anwesend / kurze Abwesenheit / lange Abwesenheit“. Die Auswahl erscheint, sobald die *Anwesenheit*
  gespeichert ist; eigene Werte lassen sich weiterhin eintippen. Bereits eingetragene Zustände bleiben
  erhalten.

## [1.3.8] – 2026-12-13

### Neu
- **Urlaub berücksichtigen:** Unter *Messung & Prognose* gibt es das Feld *Anwesenheit*. Zeigt es eine
  lange Abwesenheit, plant die Integration nur mit der Grundlast statt mit deinem gewohnten Verbrauch –
  die Batterie lädt dann nicht unnötig aus dem Netz – und lässt diese Zeit beim Lernen weg. Kurze
  Abwesenheiten ändern nichts. Geeignet sind z. B. ein Helfer mit dem Zustand „lange Abwesenheit“, eine
  Personengruppe (abwesend ab 24 h), die Zone Home oder ein Schalter „Urlaub“. Mit einem Helfer
  *Rückkehr* (Datum und Uhrzeit) plant sie ab der Rückkehr wieder normal und lädt rechtzeitig vor. Die
  Kachel *Aktion*, die Karte *Energiefluss* und die *Diagnose* zeigen, wenn mit der Grundlast geplant
  wird.

## [1.3.7] – 2026-12-13

### Neu
- **Regelmäßig voll laden:** Unter *Strategie* gibt es *Regelmäßig voll laden (Tage)*. Trägst du z. B.
  14 ein, lädt die Batterie spätestens alle 14 Tage einmal ganz voll – im günstigsten Zeitfenster.
  Viele Batterien (vor allem LFP, z. B. EcoFlow) gleichen ihre Ladestandsanzeige nur nahe 100 % ab;
  ohne gelegentliches Vollladen zeigt sie mit der Zeit falsch an. Eine volle Ladung im Alltag zählt
  mit. Die *Diagnose* zeigt, wann die Batterie zuletzt voll war und wann die nächste volle Ladung
  fällig ist.

### Geändert
- **Ein ungewöhnlicher Durchlauf verschiebt den Wirkungsgrad nicht mehr allein:** Der gemessene
  Wirkungsgrad wird erst ab drei Messungen für die Planung genutzt und ist dann der Median der letzten
  fünf. Bisher reichten zwei – ein langsamer Durchlauf über zwei Tage (z. B. 65 % statt 85 %) zog den
  Wert auf 75 %, und die Batterie lud kaum noch aus dem Netz. Die *Diagnose* zeigt jetzt denselben Wert,
  mit dem geplant wird.
- **Die Batterie wird nicht mehr unnötig vor einem teuren Morgen geleert:** Solange die Preise für
  morgen noch fehlen, schätzt der Planer sie aus denselben Uhrzeiten von heute und hebt Energie auf,
  wenn sie morgen früh voraussichtlich mehr spart als heute Nachmittag. Gekauft wird für so eine
  Schätzung nichts.

## [1.3.6] – 2026-12-11

### Geändert
- **Neues Aussehen für die Karte „Energiefluss“:** PV, Netz und Batterie sind jetzt farbige Kreise
  mit Leistung und Zustand darin, leuchtende Punkte wandern in Flussrichtung – umso schneller, je mehr
  Strom fließt –, und der Ring um das Haus zeigt, woher der Strom gerade kommt. Dahinter liegt ein
  Himmel, tagsüber hell und nachts mit Mond und Sternen; abschalten lässt er sich mit *Himmel im
  Hintergrund ausblenden*. Schwarz-Weiß für E-Ink-Displays bleibt ohne Bewegung und Hintergrund.

## [1.3.5] – 2026-12-11

### Neu
- **Karte „Energiefluss“ – was passiert gerade?** Eine neue Dashboard-Karte zeigt auf einen Blick, was der
  Batterieplaner gerade macht (z. B. *Versorgt das Haus*) und woher der Strom kommt: in der Mitte das Haus mit seinem
  Verbrauch, darum PV, Netz und Batterie. Bewegte Linien zeigen jeden Weg mit Leistung – auch wenn PV oder Netz die
  Batterie direkt laden –, an der Batterie steht, ob sie lädt, liefert oder hält. Darunter siehst du, welcher Anteil
  gerade aus PV, Batterie und Netz kommt – z. B. „Batterie 88 % · Netz 12 %“ –, dazu Preis jetzt, Ladestand, Ersparnis
  heute, den nächsten Schritt und das günstigste Zeitfenster für ein Gerät (wie in „Günstige Zeiten“, Laufzeit
  einstellbar). Hinzufügen über *Karte hinzufügen → Energiefluss (Smart Battery Planner)*; auch mit *Schwarz-Weiß* für
  E-Ink-Displays.

## [1.3.4] – 2026-12-11

### Neu
- **Bilanz: Wie viel bringt die Planung wirklich?** Ein neuer Reiter *Bilanz* in der Seitenleiste
  vergleicht deine Stromkosten *ohne Batterie*, mit einer *Batterie ohne Planung* (die nur Sonnenstrom
  speichert) und *mit Planung* – z. B. „Die Batterie hat 1,15 € gespart, davon 1,03 € durch die
  Planung.“ Darunter stehen je Monat die Summen: aus dem Netz und aus PV geladen, entladen, ins Netz
  eingespeist und gespart. Die Zahlen kommen aus der Statistik von Home Assistant, du siehst sie also
  sofort auch für die vergangenen Wochen.

## [1.3.3] – 2026-12-09

### Neu
- **„Günstige Zeiten“ für E-Ink- und Wanddisplays anpassen:** In den Karteneinstellungen stellst du
  jetzt die *Schriftgröße* und die *Größe des aktuellen Preises* in Prozent ein – z. B. 140 %, damit die
  Karte aus ein paar Metern lesbar ist. Auf Displays ohne Touch blendest du die Laufzeit-Knöpfe aus; die
  Karte zeigt dann die *Vorausgewählte Laufzeit*. Auch der Zeitstrahl und die Erklärung der Symbole
  lassen sich ausblenden.

## [1.3.2] – 2026-12-08

### Geändert
- **Verständlichere Kachel „Gemessener Wirkungsgrad“:** Statt „misst: 1/2“ steht dort vor der ersten
  Messung „wird gemessen“ mit dem Fortschritt. Danach zeigt die Kachel den Messwert und darunter z. B.
  „vorläufig (1 von 2 Messungen) · nächste zu 40 % fertig“ – genutzt wird der Messwert ab der zweiten
  Messung. Fährst du mit der Maus über die Kachel, erklärt sie, wann eine Messung fertig ist.

## [1.3.1] – 2026-12-08

### Neu
- **„Günstige Zeiten“ startet mit deiner Laufzeit:** In den Karteneinstellungen gibt es jetzt
  *Vorausgewählte Laufzeit*. Trägst du z. B. 2 ein, zeigt die Karte beim Öffnen immer die Zeitfenster
  für 2 Stunden – ideal für Wandtablets und E-Ink-Displays. Leer gelassen merkt sie sich wie bisher
  die zuletzt gewählte Laufzeit.

### Geändert
- **Verständlichere Namen:** Der Eintrag in der Seitenleiste heißt jetzt *Batterieplaner* (bei
  englischer Sprache *Battery planner*), der Reiter *Verlauf & Planung* heißt *Verlauf & Plan*. Beim
  Hinzufügen einer Karte findest du *Batterieplan (Smart Battery Planner)* und *Günstige Zeiten (Smart
  Battery Planner)* – jetzt in deiner Sprache. Vorhandene Karten im Dashboard bleiben unverändert.

## [1.3.0] – 2026-12-07

### Neu
- **Karte „Günstige Zeiten“ – wann waschen?** Eine neue Dashboard-Karte zeigt den Strompreis jetzt
  (günstig, mittel oder teuer), sagt dir, ob du jetzt starten oder besser warten solltest, und listet
  die günstigsten Zeitfenster für die gewählte Laufzeit – z. B. „Besser warten: ab 12:00 rund 10 ct ☀,
  spart etwa 0,33 € bei 2 h“. Sonnenstrom, den die Batterie nicht mehr aufnehmen kann, zählt dabei mit
  deiner Einspeisevergütung. Hinzufügen über *Karte hinzufügen → Smart Battery Planner – Günstige
  Zeiten*. Für E-Ink-Displays gibt es die Einstellung *Schwarz-Weiß*: ohne Farben und Grautöne, das
  Preisband dann weiß (günstig), schraffiert (mittel) und schwarz (teuer).
- **Schwarz-Weiß auch für die große Karte:** Im Karteneditor unter *Anzeige* gibt es jetzt
  *Schwarz-Weiß (für E-Ink-Displays)*. Die geplanten Aktionen erscheinen dann als Muster – Laden
  schwarz, Entladen schraffiert, Einspeisen gepunktet –, Ladestand, PV, Verbrauch und Kosten der
  gespeicherten Energie unterscheiden sich durch ihr Strichmuster.

## [1.2.9] – 2026-12-07

### Neu
- **Wirkungsgrad aus deinen Mess-Steckdosen:** Hast du *AC-Ladeleistung der Batterie* (Steckdose vor
  dem Ladegerät) und *Wechselrichter-Ausgangsleistung* eingetragen, misst die Integration den
  Wirkungsgrad jetzt selbst an diesen Steckdosen – ganz ohne dein Zutun. Das ist ehrlicher als die
  Zähler der Batterie, weil auch die Verluste im Ladegerät mitzählen, und klappt auch, wenn die Batterie
  ihre Zähler nicht mehr meldet. Durchläufe mit nennenswerter Sonne werden übersprungen. Die bisherige
  Messung beginnt dabei einmal neu.
- **Fortschritt der Wirkungsgrad-Messung:** Solange noch gemessen wird, zeigt die Kachel *Gemessener
  Wirkungsgrad* in der Seitenleiste, wie viele Messungen schon vorliegen und wie weit die nächste ist –
  z. B. „misst: 1/2“ und „nächste Messung: 60 %“. Bei 100 % fehlt nur noch, dass die Batterie wieder
  auf den Ladestand vom Beginn kommt.
- **Verlauf & Planung: eigener Zeitraum und die nächsten 2 Tage:** Neben den festen Zeiträumen gibt es
  jetzt *Nächste 2 Tage* (der ganze Plan ab jetzt) und *Zeitraum*, mit dem du Beginn und Ende per Datum
  wählst – z. B. „vom 1. bis 5. Dezember“.

### Geändert
- **Klarere Zeitraum-Knöpfe in Verlauf & Planung:** *7 Tage* und *30 Tage* heißen jetzt *Letzte 7 Tage*
  und *Letzte 30 Tage* und stehen vorne, sodass die Knöpfe von der Vergangenheit bis in die Zukunft
  geordnet sind.

### Behoben
- **Wirkungsgrad blieb nach Neustarts unbekannt oder unplausibel:** Nach einem Neustart von Home
  Assistant zählte der alte Stand der Batteriezähler fälschlich als frische Änderung. Das ist behoben.

## [1.2.8] – 2026-12-06

### Geändert
- **Ausfälle stehen im Protokoll:** Fallen Preisquelle, PV-Prognose oder Ladestand-Sensor aus, steht das
  jetzt einmal im Home-Assistant-Protokoll – und noch einmal, sobald sie wieder da sind. So siehst du
  hinterher, wann z. B. die Cloud-Batterie nicht erreichbar war.
- **Aufgeräumtere Geräteseite bei neuen Einrichtungen:** *Lade-Schwellenpreis*, *Wirkungsgrad für
  Planung* und *Verbrauchsprognose 24 h* sind bei einer neuen Einrichtung zunächst ausgeschaltet. Wer
  sie braucht, schaltet sie auf der Geräteseite ein. Bei bestehenden Einrichtungen bleibt alles, wie
  es ist.

### Behoben
- **Beim Löschen bleiben keine Daten zurück:** Löschst du eine Batterie unter *Geräte & Dienste*,
  verschwinden jetzt auch ihr gelernter Verbrauch, die Ersparnis und der gemessene Wirkungsgrad.
  Richtest du sie später neu ein, beginnt sie sauber von vorn.

## [1.2.7] – 2026-12-03

### Neu
- **Messungen neu beginnen – direkt in der Diagnose:** Unter *Diagnose* gibt es jetzt Knöpfe für
  *Ersparnis zurücksetzen*, *Wirkungsgrad neu messen* und *PV-Prognose neu abgleichen*, jeweils mit
  Sicherheitsabfrage. Praktisch, wenn alte Werte nach einer Umstellung nicht mehr passen.
- **Seit wann gespart wird:** Die Kachel *Ersparnis gesamt* in der Seitenleiste zeigt jetzt, seit wann
  die Ersparnis zählt – seit der Einrichtung oder seit dem letzten Zurücksetzen.

### Geändert
- **Nach dem Wechsel von Sensoren startet die passende Messung von selbst neu:** Trägst du andere
  Zähler für geladene und entladene Energie ein, misst die Integration den Wirkungsgrad neu; änderst du
  PV-Erzeugung oder PV-Prognose, beginnt der Abgleich der Prognose von vorn.

## [1.2.6] – 2026-12-02

### Behoben
- **„Die gespeicherte Energie passt nicht zum Ladestand“ verschwand nicht von selbst:** War Energie in
  der Batterie, die kein Zähler gemeldet hatte (etwa weil sie vor dem letzten Update geladen wurde),
  blieben die Kosten der gespeicherten Energie bei 0. Die Integration nimmt diese Energie jetzt mit dem
  aktuellen Strompreis auf – wie beim ersten Start – und verrechnet sie, sobald der Batteriezähler sie
  später meldet.
- **Entladen wurde bei schwankendem Ladestand etwas zu hoch gezählt:** Springt der Ladestand zwischen
  zwei Werten hin und her (z. B. 99 → 100 → 99 %), zählt dieses Prozent nur noch einmal.

## [1.2.5] – 2026-12-02

### Neu
- **Knopf „Ersparnis zurücksetzen“:** Waren die Ersparnis-Werte durch eine frühere Einrichtung
  verfälscht, zählst du sie damit ab jetzt neu. Die gespeicherte Energie und ihre Kosten bleiben.

### Geändert
- **Diagnose nennt den Ladestand-Sensor beim Namen:** Du siehst, ob der Wert vom Haupt-Sensor oder vom
  zweiten Sensor kommt und von welchem Gerät.

### Behoben
- **Kosten der gespeicherten Energie blieben bei 0, obwohl die Batterie aus dem Netz geladen hatte:**
  Manche Batterien (z. B. EcoFlow über die Cloud) aktualisieren ihren Zähler für geladene Energie nur
  selten, etwa einmal am Tag. Was der Zähler für Netzladen (z. B. eine Mess-Steckdose vor der Batterie)
  misst, zählt jetzt sofort – auch für die Ersparnis. Holt der Batteriezähler später auf, wird nichts
  doppelt gezählt. Ebenso zählt Entladen sofort über den sinkenden Ladestand – mit dem Strompreis zu
  dieser Zeit statt dem von Mitternacht. Die *Diagnose* weist auf so einen trägen Zähler hin.
- **Gemessener Wirkungsgrad wird mit selten aktualisierten Zählern nicht mehr verfälscht:** Gemessen
  wird nur noch, wenn die Zähler der Batterie gerade frisch sind. Ältere Zwischenstände werden nach dem
  Update einmalig verworfen; die Messung beginnt neu.
- **Diagnose meldete „0 Weck-Impulse haben die Batterie nicht zurückgeholt“, obwohl sie Werte lieferte:**
  Ein alter, erfolgloser Weckversuch erscheint jetzt nur noch als Info, solange die Batterie wieder
  antwortet.

## [1.2.4] – 2026-12-02

### Neu
- **Im Diagramm sehen, wann heute schon geladen und entladen wurde.** Im grauen Vergangenheitsbereich
  sind die Zeiten, in denen die Batterie aus dem Netz geladen, das Haus versorgt oder PV eingespeist hat,
  jetzt schraffiert in der Farbe der Aktion markiert – gut zu unterscheiden vom Plan rechts daneben. In
  der Seitenleiste ist das immer an; in der Dashboard-Karte schaltest du es im Karteneditor unter
  *Anzeige → Vergangene Aktionen zeigen* ein.

## [1.2.3] – 2026-12-01

### Neu
- **Sehen, was die Batterie als Nächstes vorhat – und warum.** Aus dem Reiter *Historie* wird
  *Verlauf & Planung*: Unter der Linie *Jetzt* stehen die geplanten Abschnitte mit Uhr-Symbol, jeweils
  mit Ladestand, Energie, Preis, erwarteter Ersparnis und einem Grund – zum Beispiel „Günstig laden für
  die teuren Stunden ab 18:00“ oder „Batterie leer – wartet auf günstigen Strom oder Sonne“. Mit
  *Morgen* siehst du den Plan für morgen, mit *Vergangenheit* und *Planung* blendest du einen Teil aus.
- **Aufweckversuche nachvollziehen:** Weckt die Integration eine Batterie per kurzem Netzladen, erscheint
  das als eigene Zeile in *Verlauf & Planung* (mit Ergebnis), im Logbuch von Home Assistant und in der
  *Diagnose* – auch nach einem Neustart.

### Geändert
- **„Batterie bei Verbindungsverlust aufwecken“ steht jetzt bei der Batterie:** In den Einstellungen
  der Seitenleiste findest du die Option unter *Batterie → Erweitert* statt unter *Laden aus dem Netz*.
- **Diagnose erkennt neue Sensoren:** Liefert ein Sensor erst seit Kurzem Werte – etwa weil du ihn
  gerade neu eingetragen hast oder Home Assistant frisch installiert ist –, meldet die Diagnose das
  nicht mehr als Problem. Sie zeigt, seit wann Werte da sind und ab wann der Lernzeitraum gefüllt ist.
  Fehlen Werte mittendrin, nennt sie die möglichen Gründe.

## [1.2.2] – 2026-12-01

### Neu
- **Leere Batterie meldet sich wieder:** Manche Batterien (z. B. EcoFlow Delta) schalten bei 0 % ihr
  WLAN ab und kommen erst zurück, wenn sie kurz Netzstrom bekommen. Mit der neuen Option *Batterie bei
  Verbindungsverlust aufwecken* (unter *Laden aus dem Netz → Erweitert*) übernimmt das die
  Integration: Kommt zum Beispiel nach einem Neustart 10 Minuten lang kein Ladestand, schaltet sie das
  Netzladen für 20 Sekunden ein – höchstens dreimal. Eine eigene Automation dafür brauchst du nicht
  mehr. Standardmäßig ist die Option aus.

### Behoben
- **Nach einem Neustart wurde nicht mehr geplant, wenn die Batterie leer und offline war:** Ohne
  Ladestand blieb die Planung stehen, und es wurde auch nicht aus dem Netz geladen – die Batterie blieb
  leer. Jetzt plant die Integration in diesem Fall, als wäre die Batterie leer, und lädt weiter, sobald
  es sich lohnt. Kommt wieder ein echter Wert, rechnet sie sofort damit. Auch mit einem älteren,
  gespeicherten Ladestand wird jetzt wie geplant geladen statt bis zu 12 Stunden zu warten.

## [1.2.1] – 2026-12-01

### Geändert
- **Klarer, worum es bei „Betriebsmodus“ geht:** Der Bereich in den Einstellungen der Seitenleiste
  heißt jetzt *Betriebsmodus von Batterie oder Wechselrichter* und erklärt, wofür er da ist: Hat deine
  Batterie oder dein Wechselrichter eine Modus-Auswahl (z. B. „Vorrang Speichern“ / „Vorrang
  Versorgen“), stellt die Integration sie je nach Plan um. Ohne so eine Auswahl bleibt er leer.
- **Strategie übersichtlicher:** In der Seitenleiste steht jede Regel in einem eigenen einklappbaren
  Block mit Überschrift – *Immer laden unter einem Preis*, *Negative Strompreise*, *Voll laden, wenn
  günstig*, *Zuschlag auf den Verbrauch*, *Netzdienliches PV-Laden* und *Erweitert*. Die Optionen einer
  Regel (z. B. die Zahl der günstigsten Stunden) stehen direkt darin. Auch unter *Konfigurieren* folgen
  die Zusatzoptionen jetzt direkt der Regel, zu der sie gehören, statt am Ende des Formulars.
- **Diagramm in der Seitenleiste zeigt die Kosten der gespeicherten Energie** – wie viel eine kWh in
  der Batterie im Verlauf gekostet hat und wie sich das nach Plan entwickelt.
- **Diagnose nennt die Einstellung beim richtigen Namen:** Statt „Verschleißkosten“ heißt es jetzt wie
  im Formular *Mindest-Preisvorteil*.

## [1.2.0] – 2026-12-01

### Neu
- **„Warum lädt sie heute Nacht nicht?“ – die Antwort steht jetzt in der Seitenleiste.** Der neue
  Reiter *Diagnose* erklärt den aktuellen Plan mit Zahlen: wann Strom am günstigsten ist, was eine kWh
  aus der Batterie dann mit Verlusten kostet und wie viel Verbrauch in den teuren Stunden erwartet
  wird. Außerdem prüft er deine Einrichtung: Liefern alle Sensoren Werte? Reicht ihr Verlauf zum
  Lernen? Wirkt der gelernte Verbrauch plausibel? Dazu Wirkungsgrad, gespeicherte Energie, Ersparnis
  und PV-Prognose – jeweils mit einem Hinweis, was du ändern kannst.
- **Einmal günstig voll laden – mit einem Klick.** Der neue Modus *Einmal günstig voll laden* lädt die
  Batterie im günstigsten Zeitfenster der nächsten 24 Stunden bis zum maximalen Ladestand und schaltet
  danach von selbst zurück auf *Automatisch*. Praktisch, wenn du z. B. morgen viel Strom brauchst.
- **Die PV-Prognose lernt dazu.** Die Integration vergleicht die Prognose täglich mit der gemessenen
  PV-Erzeugung und gleicht sie je Tagesstunde an – liefert die Prognose zum Beispiel morgens immer zu
  viel, weil ein Baum die Module verschattet, plant sie dort künftig weniger Sonne ein. Einzelne
  Wolkentage fallen dabei nicht ins Gewicht. Die Kachel *PV-Prognose* in der Seitenleiste zeigt, wie
  genau die Prognose ist; weicht sie dauerhaft stark ab, gibt es einen Hinweis unter *Reparaturen*.
  Abschalten lässt sich das unter *PV-Prognose automatisch anpassen*.
- **Mehrere PV-Prognosen auf einmal:** Unter *PV-Prognose* kannst du jetzt mehrere Einträge wählen,
  z. B. je einen für Süd- und Westdach – sie werden zusammengezählt.

### Geändert
- **Einstellungen in der Seitenleiste nach Themen geordnet:** statt nach Einrichtungsschritten jetzt
  *Batterie*, *Laden aus dem Netz*, *Entladen & Wechselrichter*, *Betriebsmodus des Geräts*,
  *Stromzähler & Verbrauch*, *PV & Prognose*, *Strompreis* und *Strategie*. So steht zum Beispiel alles
  zum Netzladen – Schalter, Ladeleistung und Messung – an einer Stelle.

### Behoben
- **Zu wenig Netzladen, weil der Abendverbrauch zu niedrig gelernt wurde:** Fehlten im Verlauf Werte
  des Wechselrichters, sah es so aus, als bräuchte das Haus abends fast nichts, während die Batterie es
  versorgte – und die Planung lud kaum. Solche Stunden zählen jetzt beim Lernen nicht mehr mit. Die
  *Diagnose* zeigt, ob deine Sensoren genug Verlauf haben.
- **Kosten der gespeicherten Energie blieben auf einem alten Wert stehen,** obwohl die Batterie fast
  leer war. Sie werden jetzt laufend mit dem Ladestand abgeglichen.

## [1.1.0] – 2026-12-01

### Neu
- **Rückblick: Was hat die Batterie wann gemacht?** Der neue Reiter *Historie* in der Seitenleiste
  zeigt Zeile für Zeile, wann die Batterie aus dem Netz geladen, Sonnenstrom gespeichert, das Haus
  versorgt oder gewartet hat – jeweils mit Ladestand, Energiemenge, Strompreis und dem, was du dabei
  gespart hast. So siehst du zum Beispiel auf einen Blick, wie viel Sonnenstrom gestern in die Batterie
  ging oder ob nachts zu einem günstigen Preis geladen wurde. Wähle heute, gestern, 7 oder 30 Tage,
  blende einzelne Aktionen aus und sortiere nach jeder Spalte.

## [1.0.4] – 2026-12-01

### Behoben
- **Beim Halten floss kein Sonnenstrom ins Haus** (z. B. beim EcoFlow PowerStream): Die Batterie
  wartete zwar wie geplant, der Strom der Solarmodule wurde aber nicht ins Haus weitergegeben. Jetzt
  nutzt das Haus beim Halten den Sonnenstrom, und die Nulleinspeisung folgt dem Verbrauch genauer statt
  in groben 100-W-Schritten.

  *Tipp:* Entlädt die Batterie trotz „Halten“, regelt oft die Hersteller-App mit – etwa ein in der
  EcoFlow-App verknüpfter Smartmeter. Die FAQ erklärt, wie du das abschaltest.

## [1.0.3] – 2026-11-30

### Neu
- **Seitenleiste:** Kachel „Kosten gespeicherte Energie“ – was eine kWh in der Batterie im Schnitt
  gekostet hat, direkt neben dem aktuellen Strompreis. Liegt der Preis darüber, spart Entladen.

## [1.0.2] – 2026-11-30

### Geändert
- **Seitenleiste:** Der Hinweis zum Assistenten erklärt jetzt, wann er hilft (Gerät getauscht,
  Mess-Steckdose ergänzt, neue Integration) und was er macht – die Felder passend zu deiner Anlage neu
  vorbelegen.

## [1.0.1] – 2026-11-30

### Behoben
- **Integration startete mit Version 1.0.0 nicht** („No module named 'voluptuous_serialize'“) – mit
  aktuellen Home-Assistant-Versionen läuft sie wieder, einschließlich der Seitenleiste.
- Sollte die Seitenleiste einmal nicht geladen werden können, startet die Integration trotzdem.

## [1.0.0] – 2026-11-30

Erste stabile Version: Die Integration plant, steuert und wertet aus, bringt eine Dashboard-Karte und
einen Einrichtungs-Assistenten mit – und jetzt eine eigene Seite in der Seitenleiste.

### Neu
- **Alles an einem Ort:** Der neue Eintrag *Battery Planner* in der Seitenleiste zeigt auf einen Blick,
  was die Batterie gerade tut, wie voll sie ist, was der Strom kostet und wie viel du schon gespart
  hast – mit dem Diagramm darunter. Den Modus schaltest du direkt dort um.
- **Einstellungen ohne Klickstrecke:** Alle Einstellungen stehen auf einer Seite untereinander statt in
  einem Menü mit vielen Schritten. Jeder Bereich lässt sich einzeln speichern.

## [0.11.0] – 2026-11-30

### Neu
- **Einrichtung, die deine Anlage kennt:** Der Assistent fragt zuerst, wie deine Batterie angeschlossen
  ist und von welchen Herstellern Batterie, Wechselrichter und Stromzähler stammen. Danach schlägt er
  nur noch passende Sensoren und Schalter dieser Geräte vor – du musst nicht mehr in langen Listen
  suchen. Gibst du deine Mess-Steckdosen an, trägt er deren Werte gleich an der richtigen Stelle ein.
- **Anlage geändert?** Unter *Konfigurieren → Anlage & Assistent* beantwortest du die Fragen erneut,
  etwa nach einem Gerätetausch, und bekommst neue Vorschläge.

### Geändert
- **„Wenn laden, dann voll“ lädt zuverlässiger voll:** Die Batterie nutzt dafür die ganze günstige
  Zeit, nicht nur einzelne Viertelstunden.

## [0.10.0] – 2026-11-30

### Neu
- **Voll laden, wenn günstig** (Strategie): füllt die Batterie zusätzlich zur Kostenoptimierung bis
  zum maximalen Ladestand – wahlweise *Wenn laden, dann voll* (jedes geplante Netzladen endet mit
  voller Batterie), *Günstigste Stunden des Tages* (die günstigsten x Stunden jedes Tages) oder
  *Deutlich unter Durchschnitt* (mindestens x % unter dem Durchschnitt der nächsten 24 Stunden).
- **Zuschlag auf den Verbrauch** (Strategie): der Plan rechnet mit x % mehr Verbrauch und lädt
  entsprechend mehr – eine Reserve, falls der Verbrauch höher ausfällt.

## [0.9.2] – 2026-11-30

### Geändert
- **Karte:** Fehlt im heutigen Verlauf ein Ladestand-Wert, zeigt der Tooltip „Ladestand: Wert fehlt“ –
  so ist eine Lücke von einem Ladestand von 0 % zu unterscheiden.
- **Karte: Kosten der gespeicherten Energie auch für heute** – ist die Linie eingeblendet, zeigt sie für
  die Vergangenheit den Verlauf des Sensors „Kosten gespeicherte Energie“ (etwas blasser), ab jetzt den
  Plan. Der Tooltip nennt den Wert auch für vergangene Viertelstunden.

## [0.9.1] – 2026-11-30

### Geändert
- **Karte:** Fehlen im Ladestand-Verlauf Werte für mehr als 30 Minuten, bleibt die Lücke offen, statt
  sie mit einer Geraden zu überbrücken. Einzelne Werte erscheinen als Punkt – so ist der aktuelle
  Ladestand auch direkt nach dem Update sichtbar.

## [0.9.0] – 2026-11-30

### Neu
- **Sensor „Ladestand (Planung)“:** der Ladestand, mit dem die Integration plant – vom
  Ladestand-Sensor, vom zweiten Sensor oder geschätzt; das Attribut `source` nennt die Quelle.
  Geeignet für eigene Dashboards und Automationen, weil er bei Verbindungsabbrüchen weiterläuft.

### Behoben
- **Karte: Der Ladestand-Verlauf brach ab**, sobald der eingetragene Ladestand-Sensor keine Werte
  mehr lieferte, und zeigte davor dessen veralteten Wert. Er folgt jetzt dem Sensor
  „Ladestand (Planung)“ und läuft damit über Verbindungsabbrüche hinweg weiter. Für die Zeit vor dem
  Update zeigt die Karte wie bisher den eingetragenen Sensor.

## [0.8.0] – 2026-11-30

### Neu
- **Karte: Kosten der gespeicherten Energie** (zuschaltbar): eine Linie auf der Preisachse zeigt, was
  eine kWh in der Batterie entlang des Plans durchschnittlich gekostet hat – Netzladen zum Preis beim
  Laden, PV zur Einspeisevergütung. So lässt sie sich direkt mit dem Strompreis vergleichen.
- **Karte: eigene Achse für den Ladestand (%)** (zuschaltbar).
- Neues Attribut `sc` im Plan des Sensors „Aktion“ (geplante Kosten der gespeicherten Energie).

## [0.7.2] – 2026-11-30

### Behoben
- **Gespeicherte Werte unter „Erweitert“ wurden in den Optionen leer angezeigt** – und optionale
  Sensoren dort (z. B. *Aus dem Netz geladene Energie*) gingen beim Speichern verloren. Jetzt zeigt
  jedes Feld seinen gespeicherten Wert. Bitte einmal prüfen, ob unter *Messung & Prognose →
  Erweitert* alle Sensoren eingetragen sind, und fehlende neu auswählen.
- Wird ein Abschnitt nicht mitgesendet, bleiben seine Einstellungen unverändert.

## [0.7.1] – 2026-11-30

### Behoben
- **Leere Felder unter „Erweitert“:** Einstellungen, die eine ältere Version noch nicht gespeichert
  hatte (z. B. Grundlast, Lernzeitraum, Anteil am Hausverbrauch, Faktor PV-Prognose), erscheinen in
  den Optionen jetzt mit ihrem Standardwert statt leer.

### Geändert
- Klarere Feldbeschreibungen im Bereich *Messung & Prognose*, vor allem für *AC-Ladeleistung der
  Batterie* und *Aus dem Netz geladene Energie* (typisch: Leistung und Energiezähler einer
  Mess-Steckdose vor der Batterie).

## [0.7.0] – 2026-11-30

### Neu
- **Dashboard-Karte anpassbar:** Im Karteneditor lässt sich unter „Anzeige“ festlegen, welche Elemente
  erscheinen – jede Aktion (Aus Netz laden, Entladen, PV einspeisen), PV-Prognose, PV (Ist),
  Ladestand, Verbrauch, Verlauf und Kennzahlen. Unter „Farben“ ist jede Farbe einzeln wählbar.
  Ausgeblendete Aktionen erscheinen als normale Preisfläche. Ohne Änderung sieht die Karte aus wie
  bisher; alle Optionen gehen auch per YAML.

## [0.6.0] – 2026-11-30

### Geändert
- **Einfachere Einrichtung:** Jeder Schritt zeigt nur die wichtigsten Felder; selten benötigte
  Einstellungen liegen im eingeklappten Abschnitt „Erweitert“ (in der Strategie zusätzlich
  „Netzdienliches Laden“). Aus gut 40 Feldern werden bei der Einrichtung rund 20.
- Die **Strategie** ist nicht mehr Teil der Ersteinrichtung; sie startet mit Standardwerten und wird
  bei Bedarf im Menü der Optionen eingestellt.
- Bestehende Einstellungen bleiben unverändert erhalten.

## [0.5.0] – 2026-11-30

### Neu
- **Zweiter Ladestand-Sensor** (optional, Schritt *Batterie*), z. B. der Wechselrichter. Liefern beide
  einen Wert, gilt der zuletzt gemeldete; ein Wert von 0 vom zweiten Sensor gilt als „offline“.
- **Ladestand bei Ausfällen schätzen:** Fehlt jeder aktuelle Wert, wird der Ladestand bis zu 12 Stunden
  aus den gemessenen Leistungen fortgeschrieben (AC-Laden, Wechselrichter-Ausgang, PV) und mit dem
  nächsten echten Wert abgeglichen. Netzladen bleibt dabei möglich.
- **Veraltete Werte erkennen:** Cloud-Geräte lassen bei Verbindungsabbruch oft den alten Wert stehen.
  Ein Wert, der länger als 30 Minuten nicht gemeldet wurde, gilt als veraltet, wenn eine neuere Quelle
  existiert oder die Energiebilanz eine deutliche Änderung zeigt.
- Neue Status am Sensor „Aktion“: `soc_fallback`, `soc_estimated`.

## [0.4.1] – 2026-11-30

### Geändert
- **Kurze Ladestand-Aussetzer überbrücken:** Meldet der Ladestand-Sensor kurzzeitig „unbekannt“ (z. B.
  Cloud-Gerät nach einem Neustart), plant die Integration bis zu 30 Minuten mit dem letzten bekannten
  Wert weiter – auch über einen Neustart hinweg. Aus dem Netz geladen wird erst wieder mit aktuellem Wert.
- **Sofort neu planen**, sobald der Ladestand wieder vorliegt, statt bis zur nächsten 5-Minuten-Runde
  zu warten.
- **Vorschlag für Modus-Auswahlen:** Laden aus dem Netz → speichernde Option; Halten nutzt dieselbe
  Option wie Entladen, wenn eine Entladeleistung gesteuert wird (die Leistung hält dann die Batterie,
  PV versorgt weiter das Haus).

## [0.4.0] – 2026-11-30

### Neu
- **Modus-Auswahl steuern:** Im Schritt *Steuerung* lässt sich eine beliebige Auswahl-Entität
  (`select`/`input_select`) eintragen, z. B. der Betriebs- oder Prioritätsmodus eines Wechselrichters.
  In einem Zusatzschritt ordnest du jeder Aktion (Laden, Halten, Entladen, PV einspeisen) eine Option
  zu; passende Optionen werden vorgeschlagen. Beispiel EcoFlow PowerStream „Power supply mode“.
- Die automatische Erkennung findet solche Modus-Auswahlen (z. B. „Power supply mode“).

### Geändert
- **Halten mit PV:** Beim Halten wird PV-Strom bis zum Bedarf ins Haus durchgereicht (Entladeleistung
  folgt der PV-Erzeugung), sofern ein PV-Erzeugungssensor eingetragen ist. Vorher wurde die
  Ausgangsleistung beim Halten auf 0 W gesetzt, sodass auch der PV-Strom das Haus nicht versorgte.

## [0.3.2] – 2026-11-30

### Behoben
- **PV-Prognose von Forecast.Solar** (und Open-Meteo Solar Forecast) war zerstückelt und um eine
  Stunde nach hinten verschoben: Diese Anbieter ordnen jeden Wert dem *Ende* seines Zeitraums zu und
  liefern unregelmäßige Zeitpunkte (z. B. Sonnenaufgang). Die Prognose wird jetzt lückenlos und
  zeitrichtig verteilt; Solcast (Beginn des Zeitraums) wird weiterhin korrekt behandelt.
- **Kein spekulatives Laden mehr am Ende des Planungszeitraums:** Restenergie wird mit dem
  niedrigsten bekannten Preis bewertet statt mit dem Mittelwert. Vorher konnte der Plan kurz vor dem
  Ende der bekannten Preise teuer laden, nur weil der Tag insgesamt teuer war.

## [0.3.1] – 2026-11-30

### Behoben
- Dashboard-Karte zeigte „Noch kein Plan vorhanden“, wenn in den Karteneinstellungen ein anderer
  Sensor der Integration als „Aktion“ gewählt war. Die Karte nutzt jetzt automatisch den
  Aktions-Sensor desselben Geräts; im Karten-Editor ist nur noch dieser auswählbar.
- Klarere Hinweise in der Karte, wenn ein Sensor ohne Plandaten gewählt ist oder kein Plan vorliegt
  (mit Grund, z. B. fehlende Preise).

## [0.3.0] – 2026-11-30

### Neu
- **Dashboard-Karte „Smart Battery Planner“**, wird mit der Integration ausgeliefert und automatisch
  registriert: Strompreise von heute bis zum Ende der bekannten Preise (geplante Aktionen farbig),
  PV-Prognose und heutige Ist-Erzeugung, Ladestand (Verlauf und Plan), Kennzahlen (aktuelle Aktion,
  nächstes Netzladen, Ø Ladepreis), „Jetzt“-Marker, Details beim Antippen, visueller Editor.
- Attribut `forecast` am Aktions-Sensor mit den Plandaten je Viertelstunde (nicht in der Datenbank).

## [0.2.1] – 2026-11-30

### Behoben
- Einstellungen hingen ohne Meldung im ersten Schritt fest, wenn der Ladestand-Sensor gerade nicht
  verfügbar war (z. B. Cloud-Batterie offline).
- Fehler zu nicht angezeigten Feldern erscheinen als allgemeine Meldung.

### Geändert
- Einstellungen als **Menü** (Batterie, Strompreis, Strategie, Steuerung, Messung & Prognose, Speichern).
- Ladestand-Sensor nachträglich änderbar.
- Negative Preise / „Immer laden unter“: Die Batterie wird bis zum Ende der Phase in deren
  **günstigsten Abschnitten** gefüllt statt sofort.

## [0.2.0] – 2026-11-30

### Neu
- **Automatische Erkennung** passender Entitäten im Einrichtungsassistenten (herstellerneutral).
- Einheit und Beispiel bei jedem Feld, Prüfung der Einheit beim Speichern.
- Mehrere Energiezähler pro Feld (werden addiert).
- Schritt **Strategie**: Mindest-Preisvorteil, „Immer laden unter“, volles Laden bei negativen Preisen.
- **Netzdienliches PV-Laden** (optional) mit Netzsignal Börsenpreis / eigene PV-Spitze / eigener Sensor.
- **Mehrere Batterien/Systeme**: Anteil am Hausverbrauch, mehrere Wechselrichter, Schutz vor
  Doppelbelegung von Steuer-Entitäten.
- Neues Icon und Logo.

## [0.1.0] – 2026-11-29

### Neu
- Erste Version: optimierte Lade-/Entladeplanung nach dynamischen Preisen (Tibber, Nord Pool,
  Preis-Sensoren), PV-Prognose und gelerntem Verbrauch; herstellerneutrale Steuerung mit optionaler
  Nulleinspeisung; automatische Wirkungsgrad-Messung; Ersparnis-Auswertung.

[1.2.7]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.2.7
[1.2.6]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.2.6
[1.2.5]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.2.5
[1.2.4]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.2.4
[1.2.3]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.2.3
[1.2.2]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.2.2
[1.2.1]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.2.1
[1.2.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.2.0
[1.1.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.1.0
[1.0.4]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.0.4
[1.0.3]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.0.3
[1.0.2]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.0.2
[1.0.1]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.0.1
[1.0.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v1.0.0
[0.11.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.11.0
[0.10.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.10.0
[0.9.2]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.9.2
[0.9.1]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.9.1
[0.9.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.9.0
[0.8.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.8.0
[0.7.2]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.7.2
[0.7.1]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.7.1
[0.7.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.7.0
[0.6.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.6.0
[0.5.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.5.0
[0.4.1]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.4.1
[0.4.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.4.0
[0.3.2]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.3.2
[0.3.1]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.3.1
[0.3.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.3.0
[0.2.1]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.2.1
[0.2.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.2.0
[0.1.0]: https://github.com/xaxix/smart-battery-planner/releases/tag/v0.1.0
