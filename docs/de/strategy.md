# Strategie

[English](../en/strategy.md) · **Deutsch** · [Zurück zur Startseite](../../README.de.md)

Der Planer sucht immer den Plan mit den geringsten Stromkosten. Unter *Konfigurieren → Strategie* kommen auf
Wunsch feste Regeln dazu:

| Option | Wirkung | Standard |
|---|---|---|
| **Mindest-Preisvorteil** | So viel muss eine gespeicherte kWh (nach Verlusten) mindestens sparen, damit geladen wird. Deckt den Verschleiß der Batterie ab und verhindert Ladezyklen für ein paar Zehntel Cent. | 1 ct/kWh |
| **Immer laden unter** | Bei Preisen bis zu dieser Schwelle wird die Batterie voll geladen – in den günstigsten Viertelstunden dieser Phase. Leer = aus. | aus |
| **Bei negativen Preisen voll laden** | Wie oben für Preise unter 0 ct/kWh, bevorzugt in den negativsten Viertelstunden. | an |
| **Voll laden, wenn günstig** | Füllt die Batterie zusätzlich bis zum maximalen Ladestand: *Wenn laden, dann voll* – jedes geplante Netzladen endet mit voller Batterie; *Günstigste Stunden des Tages* – in den günstigsten x Stunden jedes Tages (Standard 3 h); *Deutlich unter Durchschnitt* – wenn der Preis mindestens x % unter dem Durchschnitt der nächsten 24 Stunden liegt (Standard 20 %). Geladen wird jeweils in den günstigsten Abschnitten. | aus |
| **Zuschlag auf den Verbrauch** | Der Plan rechnet mit so viel mehr Verbrauch als gelernt und lädt entsprechend mehr – eine Reserve, falls der Verbrauch höher ausfällt. Die Verbrauchsprognose selbst bleibt unverändert. | 0 % |
| **Regelmäßig voll laden** | Alle so viele Tage einmal bis zum maximalen Ladestand laden – im günstigsten Zeitfenster oder mit Sonne. LFP-Batterien gleichen ihre Ladestandsanzeige nur nahe 100 % ab. Eine volle Ladung im Alltag zählt mit; die *Diagnose* zeigt, wann zuletzt voll und wann die nächste fällig ist. | 0 (aus) |
| **Gemessenen Wirkungsgrad verwenden** (Bereich Batterie) | Aus: Es gilt immer dein eingetragener Wert, der gemessene wird nur angezeigt. | an |

> **Tipp:** Endkundenpreise inklusive Netzentgelten (z. B. Tibber) werden selten negativ, auch wenn der
> Börsenpreis es ist. Für „besonders günstig“ eignet sich die Schwelle *Immer laden unter*.

## Mehr laden, als der Plan berechnet

Der Plan lädt genau so viel, wie sich nach Verlusten lohnt. Mehr Reserve bekommst du so:

- **Ein paar Prozent mehr:** *Zuschlag auf den Verbrauch*, z. B. 10 %.
- **Wenn schon geladen wird, dann voll:** *Voll laden, wenn günstig → Wenn laden, dann voll*.
- **Jeden Tag voll:** *Voll laden, wenn günstig → Günstigste Stunden des Tages*.
- **Nur einmal:** Modus *Einmal günstig voll laden*, z. B. vor einem Tag, an dem du viel Strom brauchst. Danach
  geht es von selbst zurück auf *Automatisch*.

## Netzdienliches PV-Laden

Füllt die Sonne die Batterie ohnehin, ist es für dich egal, *wann* sie geladen wird – für das Stromnetz aber
nicht. Mit dieser Option geht PV-Strom **zuerst ins Netz, wenn er dort gebraucht wird**, und die Batterie lädt in
den Stunden, in denen ohnehin viel Strom im Netz ist (oft die Mittagsspitze).

Woran das erkannt wird, legt das **Netzsignal** fest:

- **Börsenpreis (Standard):** Niedrige Preise zeigen ein Überangebot an Strom, hohe Preise Knappheit. Die Batterie
  lädt in den günstigsten Sonnenstunden, in den teureren wird eingespeist.
- **Eigene PV-Spitze:** Die Batterie nimmt die Stunden mit dem größten eigenen Überschuss auf – das entlastet vor
  allem das Ortsnetz.
- **Eigener Sensor:** z. B. eine Netzampel oder ein Grünstromindex mit Prognose in den Attributen.

**Damit die Batterie trotzdem voll wird:** Früh eingespeist wird nur, wenn die PV-Prognose bis zum Abend die
nötige Energie **plus Reserve** (Standard 30 %) abdeckt. Alle 5 Minuten wird mit dem echten Ladestand neu
gerechnet; scheint die Sonne weniger als vorhergesagt, lädt die Batterie sofort.

**Benötigt:** PV-Prognose, PV-Erzeugungssensor und eine steuerbare Entladeleistung.
