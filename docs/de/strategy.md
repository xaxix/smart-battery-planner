# Strategie

[English](../en/strategy.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Der Planer sucht von selbst den Plan mit den geringsten Stromkosten. **Du musst hier nichts einstellen.** Wer möchte,
gibt in der Seitenleiste unter *Batterieplaner → Einstellungen → Strategie* zusätzliche Regeln vor:

| Option | Wirkung | Standard |
|---|---|---|
| **Mindest-Preisvorteil** | So viel musst du je kWh mindestens sparen, damit geladen wird. Bei 1 ct lädt die Batterie nur, wenn dir jede kWh später mindestens 1 ct bringt, Speicherverluste schon abgezogen. Das gleicht die Abnutzung der Batterie aus. | 1 ct/kWh |
| **Immer laden unter** | Solange der Strom höchstens so viel kostet, wird die Batterie voll geladen, und zwar in den günstigsten Viertelstunden dieser Zeit. Leer = aus. | aus |
| **Bei negativen Preisen voll laden** | Wie oben für Preise unter 0 ct/kWh, bevorzugt in den negativsten Viertelstunden. | an |
| **Voll laden, wenn günstig** | Lädt mehr, als der Plan für nötig hält. Es gibt drei Möglichkeiten, siehe [unten](#voll-laden-wenn-günstig). | aus |
| **Zuschlag auf den Verbrauch** | Der Plan rechnet mit so viel mehr Verbrauch als gelernt und lädt entsprechend mehr – eine Reserve, falls der Verbrauch höher ausfällt. Die Verbrauchsprognose selbst bleibt unverändert. | 0 % |
| **Regelmäßig voll laden** | Alle so viele Tage einmal bis zum maximalen Ladestand laden – im günstigsten Zeitfenster oder mit Sonne. Viele Batterien (Zelltyp LFP, steht im Datenblatt) zeigen ihren Ladestand nur dann richtig an, wenn sie ab und zu ganz voll werden. Springt die Anzeige bei dir, versuche 14 Tage. Eine volle Ladung im Alltag zählt mit; die *Diagnose* zeigt, wann zuletzt voll und wann die nächste fällig ist. | 0 (aus) |
| **Gemessenen Wirkungsgrad verwenden** (Bereich Batterie) | Aus: Es gilt immer dein eingetragener Wert, der gemessene wird nur angezeigt. | an |

> **Tipp:** Endkundenpreise inklusive Netzentgelten (z. B. Tibber) werden selten negativ, auch wenn der
> Börsenpreis es ist. Für „besonders günstig“ eignet sich die Schwelle *Immer laden unter*.

### Voll laden, wenn günstig

- ***Wenn laden, dann voll*:** Lädt der Planer ohnehin aus dem Netz, macht er die Batterie gleich ganz voll.
- ***Günstigste Stunden des Tages*:** Die Batterie wird jeden Tag in den günstigsten Stunden voll geladen, auch wenn der
  Plan es nicht für nötig hält. Voreingestellt sind 3 Stunden.
- ***Deutlich unter Durchschnitt*:** Sie wird voll geladen, wenn der Preis deutlich unter dem Durchschnitt der nächsten 24
  Stunden liegt. Voreingestellt sind 20 %.

Mehr als geplant zu laden kostet meist etwas mehr, gibt dir aber eine Reserve.

## Mehr laden, als der Plan berechnet

Der Plan lädt genau so viel, wie sich nach Verlusten lohnt. Mehr Reserve bekommst du so:

- **Ein paar Prozent mehr:** *Zuschlag auf den Verbrauch*, z. B. 10 %.
- **Wenn schon geladen wird, dann voll:** *Voll laden, wenn günstig → Wenn laden, dann voll*.
- **Jeden Tag voll:** *Voll laden, wenn günstig → Günstigste Stunden des Tages*.
- **Nur einmal:** Modus *Einmal günstig voll laden*, z. B. vor einem Tag, an dem du viel Strom brauchst. Danach
  geht es von selbst zurück auf *Automatisch*.

## Wechselnde Einspeisevergütung

Für Solarstrom, den du ins Netz abgibst, bekommst du Geld, die *Einspeisevergütung*. Die meisten bekommen einen festen
Betrag. In manchen Verträgen ändert er sich aber im Laufe des Tages. Dann stellst du in der Seitenleiste unter
*Batterieplaner → Einstellungen → Strompreis* bei **Einspeisevergütung** auf *Betrag ändert sich im Laufe des Tages
(Sensor)* um und speicherst. Danach erscheint das Feld für den Sensor deines Stromanbieters. Dein fester Betrag bleibt
gemerkt.

- **Einspeisen oder speichern:** Ist die Vergütung gerade hoch und scheint später noch genug Sonne, gibt der Planer den
  Solarstrom jetzt ins Netz und lädt die Batterie danach. Das macht er nur, wenn es mindestens 1 ct je kWh mehr bringt.
  Strom aus der Batterie verkauft er nicht.
- **Voraussetzung dafür:** Der Planer muss Solarstrom an der Batterie vorbeileiten können. Das geht, wenn er
  einstellen kann, wie viel Strom die Batterie ans Haus abgibt, und deine Solarmodule am selben Gerät hängen wie die
  Batterie. Ob das bei dir so ist,
  steht unter *Batterieplaner → Diagnose*. Geht es nicht, lädt Solarstrom wie bisher zuerst die Batterie.
- **Ersparnis und Bilanz** rechnen immer mit dem Betrag, der zu der jeweiligen Zeit galt. In der
  [Bilanz](sidebar.md#bilanz) gilt das ab dem Tag, an dem du den Sensor auswählst.
- **Fehlen Beträge:** Kennt der Sensor die nächsten Stunden noch nicht, nimmt der Planer den Betrag vom Vortag zur selben
  Uhrzeit. Kennt er auch den nicht, nimmt er den Durchschnitt der bekannten Beträge. Zeigt der Sensor nur den aktuellen Betrag, gilt dieser für alle
  Stunden. Liefert er gar nichts, zählt dein fester Betrag. Auch das steht unter *Diagnose*.

## Netzdienliches PV-Laden

„Netzdienlich“ heißt: Es hilft dem Stromnetz. **Geld sparst du damit in der Regel nicht.** Lass die Option aus, wenn dir
das nicht wichtig ist.

An sonnigen Tagen wird die Batterie ohnehin voll. Für dich ist es dann egal, *wann* sie Sonnenstrom speichert, für das
Netz aber nicht. Mit dieser Option geht Sonnenstrom **zuerst ins Netz, solange er dort gebraucht wird**. Die Batterie
lädt in den Stunden, in denen ohnehin viel Strom im Netz ist, oft mittags.

Woran das erkannt wird, legt das **Netzsignal** fest:

- **Börsenpreis (Standard):** Niedrige Preise zeigen ein Überangebot an Strom, hohe Preise Knappheit. Die Batterie
  lädt in den günstigsten Sonnenstunden, in den teureren wird eingespeist.
- **Eigene PV-Spitze:** Die Batterie lädt in den Stunden, in denen deine Module am meisten übrig haben. Das entlastet vor
  allem die Leitungen in deiner Nachbarschaft.
- **Eigener Sensor:** ein Sensor, der anzeigt, wann viel Strom im Netz ist, auch für die nächsten Stunden, z. B. ein
  Grünstromindex.

**Damit die Batterie trotzdem voll wird:** Früh eingespeist wird nur, wenn die PV-Prognose bis zum Abend die
nötige Energie **plus Reserve** (Standard 30 %) abdeckt. Alle 5 Minuten wird mit dem echten Ladestand neu
gerechnet; scheint die Sonne weniger als vorhergesagt, lädt die Batterie sofort.

**Benötigt:** PV-Prognose, PV-Erzeugungssensor und eine steuerbare Entladeleistung.
