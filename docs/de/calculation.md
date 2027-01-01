# So wird gerechnet

[English](../en/calculation.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Für alle, die es genau wissen möchten. Zum Benutzen der Integration brauchst du diese Seite nicht.

**Kurz gesagt:** Der Planer probiert für alle Viertelstunden, deren Preis bekannt ist, durch, ob Laden, Halten oder
Entladen am günstigsten ist, und nimmt die Folge mit den geringsten Stromkosten. Er lädt aus dem Netz nur, wenn der Strom
später teurer ist als jetzt, Speicherverluste eingerechnet. Verbrauch, Solarstrom und Wirkungsgrad lernt er aus deinen
Messwerten.

## Planung

Fachlich ist das eine dynamische Programmierung über alle Preisabschnitte (15 oder 60 min) und den Ladestand in
1-%-Schritten. Je Abschnitt wird *Laden aus Netz*, *Halten* oder *Entladen* gewählt, sodass die Stromkosten über den
ganzen Zeitraum am niedrigsten sind. Geladen wird nur, wenn `Preis jetzt ÷ Wirkungsgrad + Mindest-Preisvorteil <
Preis, zu dem die Energie später gebraucht wird`. Energie, die am Ende des bekannten Zeitraums noch in der Batterie
ist, behält ihren Wert: Für den Tag danach schätzt die Integration die Preise aus denselben Uhrzeiten des Vortags und
rechnet aus, was die Restenergie dort spart – die erste kWh ersetzt die teuerste Stunde, weitere günstigere Stunden,
mehr als das Haus braucht ist höchstens so viel wert wie günstiges Nachladen (Idee aus
[Akkudoktor-EOS](https://github.com/Akkudoktor-EOS/EOS)). Weil das nur eine Schätzung ist, zählt sie zur Hälfte (die
andere Hälfte zum niedrigsten bekannten Preis) und 2 ct niedriger – gekauft wird dafür nicht, die Batterie wird nur
nicht unnötig vor einem teuren Morgen geleert.

Neu geplant wird alle 5 Minuten, zu jedem Viertelstundenwechsel und sofort, wenn der Ladestand nach einem
Aussetzer wieder vorliegt.

**Lade- und Entladeleistung** sind harte Grenzen: Pro Abschnitt passt nur `Leistung × Dauer` in die Batterie (15
min bei 800 W = 0,2 kWh). Reicht das günstigste Zeitfenster nicht, nutzt der Plan die nächstgünstigen Abschnitte –
so viele, wie sich nach Verlusten lohnen.

**Günstige Phasen** (Schwelle, negative Preise): Am Ende der Phase soll die Batterie voll sein; der Planer wählt
dafür die günstigsten Abschnitte.

**Halten:** Mit PV-Erzeugungssensor reicht die Integration PV-Strom bis zum aktuellen Bedarf ins Haus durch; der
Überschuss lädt die Batterie. Bei Hybrid-Wechselrichtern fließt der PV-Strom von selbst ins Haus, die Entladeleistung
der Batterie steht dann auf 0 W.

**Kleinstmengen:** Laden oder Entladen beginnt erst ab 2 % der Kapazität. So schaltet eine volle Batterie nicht
wegen ihres Standby-Verlusts und eine leere nicht wegen des letzten Prozents hin und her.

> **Tipp:** Viele Akkus laden kurz vor voll langsamer (oft ab etwa 90 %). Trage dann eine realistische
> Ladeleistung oder einen etwas niedrigeren maximalen Ladestand ein, damit der Plan zur Ladekurve passt.

## Ersparnis

Jede geladene kWh merkt sich, was sie gekostet hat: Netzstrom den Preis beim Laden, PV-Strom die
Einspeisevergütung (Standard 0 ct, bei wechselnder Vergütung der Betrag in diesem Moment). Als PV-Strom zählt nur der Überschuss, den du sonst eingespeist hättest:
Bezieht das Haus beim Laden Strom aus dem Netz, kostet dieser Teil den aktuellen Strompreis. Mit einem
Energiezähler für das Netzladen zählt stattdessen dessen Wert. Gibt die Batterie Energie ab, muss das Haus diese
nicht zum aktuellen Preis kaufen. Die Ersparnis ist der Unterschied – inklusive der Speicherverluste. Sie wird
getrennt nach *günstigem Laden* und *PV* ausgewiesen.

**Im Detail:** Geladene Energie kommt mit ihren Kosten in einen „Topf“ (Netz: Preis beim Laden, PV:
Einspeisevergütung). Beim Entladen gilt: `entladene kWh × aktueller Preis − Kosten der verbrauchten Energie`
(inklusive Verluste). Der Topf wird laufend mit dem Ladestand abgeglichen, damit verpasste Zählerstände die Kosten
der gespeicherten Energie nicht verfälschen. Aktualisiert die Batterie ihre Zähler nur selten (manche Cloud-Geräte
einmal am Tag), zählt Netzladen sofort über den Zähler für Netzladen und Entladen über den sinkenden Ladestand;
springt der Batteriezähler später, wird damit verrechnet.

## Verbrauch lernen

Hausverbrauch = Netzbezug − Einspeisung + Wechselrichter-Ausgang − AC-Ladeleistung, aus den stündlichen
Mittelwerten des Verlaufs. Stunden, in denen einer dieser Werte fehlt, werden ausgelassen.
[Großverbraucher](appliances.md#großverbraucher) und Haushaltsgeräte mit Energiezähler werden herausgerechnet und
getrennt vorhergesagt.

## PV-Prognose abgleichen

Die Prognose jeder Stunde wird mit der gemessenen PV-Erzeugung verglichen. Nach 7 Tagen mit Messwerten wird je
Tagesstunde der Median von *gemessen ÷ Prognose* der letzten 4 Wochen angewendet (begrenzt auf 0,5–1,5). Nicht
gezählt werden Stunden mit voller Batterie (die Module werden dann abgeregelt), Stunden ohne Messwert und Tage, an
denen fast nichts gemessen wurde. Liegt die Abweichung dauerhaft unter 70 % oder über 130 %, erscheint eine
Reparaturmeldung.

## Wirkungsgrad messen

Erreicht die Batterie einen Ladestand erneut, ergibt `entladen ÷ geladen` im Zeitraum dazwischen den echten
Gesamtwirkungsgrad. Mit *AC-Ladeleistung der Batterie* und *Wechselrichter-Ausgangsleistung* zählt die Integration
selbst an den Steckdosen mit (Ausgang minus PV-Erzeugung; Durchläufe mit nennenswerter Sonne werden übersprungen),
sonst nimmt sie die Energiezähler der Batterie. Geplant wird damit ab drei Messungen, mit dem Median der letzten
fünf – ein einzelner ungewöhnlicher Durchlauf verschiebt den Plan so nicht allein.

Bei Hybrid-Wechselrichtern mit *Batterieleistung* misst die Integration direkt an der Batterie, auch bei Sonne. Was der
Wechselrichter beim Umwandeln verliert, ist darin meist nicht enthalten.

## Ladestand bei Verbindungsabbrüchen

Der Hauptsensor gilt, solange er in den letzten 30 Minuten gemeldet hat. Danach gilt der Sensor, der zuletzt gemeldet
hat. Fehlt jeder aktuelle Wert, rechnet die Integration den Ladestand bis zu 12 Stunden aus den gemessenen Leistungen
weiter und gleicht ihn mit dem nächsten echten Wert ab. Der Sensor *Ladestand (Planung)* zeigt den jeweils verwendeten
Wert; die Karte zeichnet daraus den Verlauf.

**Ohne jeden Ladestand** (z. B. nach einem Neustart, während eine leere Batterie offline ist) plant die Integration,
als wäre die Batterie leer. So wird weiter geladen, wenn es sich lohnt – das weckt viele Geräte wieder auf, und der
nächste echte Wert ersetzt die Annahme. Optional (*Batterieplaner → Geräte → Batterie → Erweiterte Einstellungen →
Batterie bei Verbindungsverlust aufwecken*) schaltet sie dann nach 10 Minuten kurz das Netzladen ein, damit eine
Batterie, die sich bei leerem Akku abschaltet, ihren Stand meldet – höchstens 3-mal im Abstand von 30 Minuten.

## Sicherheit und Ressourcen

Aus dem Netz geladen wird nur mit vorliegenden Preisen. Beim Deaktivieren der Integration wird das Netzladen
ausgeschaltet. Geschaltet wird nur bei Änderungen und mit Mindestabstand. Fehlen Preise länger als 3 Stunden,
erscheint eine Reparaturmeldung.

Die Integration nutzt nur Bibliotheken, die Home Assistant mitbringt. Die Planung läuft im Hintergrund, die
Verbrauchsstatistik wird einmal täglich gelesen, Zustände werden verzögert gespeichert, und die großen
Plan-Attribute bleiben außerhalb der Datenbank.
