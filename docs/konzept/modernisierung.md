# Konzept: Das Spiel weiter modernisieren

Stand 01.01.2027. **Etappe A ist eingebaut** (Jahreszeiten und Linienübersicht, siehe `CLAUDE.md`), **Etappe B ebenso**, für die Karte Braunschweig (Lieferverträge, Städte versorgen), und **Etappe C**: Lagerhalle, automatischer Abstand (alle Karten) und Großprojekte (Braunschweig). Alles andere ist ein Vorschlag.

## Kurzfassung

Dem Spiel fehlt nach dem Aufbau der ersten Linien ein Grund weiterzubauen, und jede neue Linie kostet viele Klicks. Mein Vorschlag:

1. **Belohnen statt bestrafen:** Lieferverträge und regionale Großprojekte geben dem Geld ein Ziel. Das geht voraussichtlich ohne C++.
2. **In Linien denken statt in Fahrzeugen:** eine Linienübersicht mit Problemliste, danach ein Assistent, der eine Linie samt Fahrzeugen und Aufträgen anlegt.
3. **Jahreszeiten zuerst, Schatten danach:** Beides läuft als Prototyp und bleibt beim heutigen Grafikstil.

Was noch offen ist, steht [am Ende](#was-du-entscheiden-musst).

## Ausgangslage

Ausgewertet sind der Spielstand vom 31.12.2026, 15:07 Uhr (Karte Braunschweig), und das Spiel zu zweit vom 29.12.2026 (Niedersachsen).

| | Spiel zu zweit, 29.12. | Spielstand vom 31.12. |
| --- | --- | --- |
| Kontostand | 14,5 und 5,3 Mio. € | 40,5 Mio. €, kein Kredit |
| Letzte Investition | vor Jahr 13 von 15 | keine in den letzten drei Wirtschaftsjahren |
| Fahrzeuge | 39 in zwei Firmen | 15 (3 Züge, 6 Straßenfahrzeuge, 6 Schiffe) |
| Genutzte Karte | rund 110 × 190 von 1024 × 1024 Feldern, 3 von 84 Werken | 111 Gleisfelder auf 1024 × 512 Feldern |

Im letzten vollen Jahr nahm die Firma vom 31.12. 8,1 Mio. € ein und gab 0,55 Mio. € für den Betrieb aus, also knapp 7 %. 70 % der Einnahmen kamen von sechs Schiffen. Die höheren Schiffspreise aus v0.7 bremsen den Anfang, lösen aber nicht das eigentliche Problem: Irgendwann ist Geld da und nichts mehr zu tun.

Höhere Kosten allein würden das Spiel nur langsamer machen. Es braucht Ziele, für die sich das Geld lohnt.

## 1. Steuerung und Bedienung

Eine Lkw-Linie führt heute durch sieben Fenster: Straßenbau-Leiste, Haltestelle, Depot bauen, Depot, Kaufliste, Fahrzeug, Aufträge. Ob sie sich lohnt, sieht man erst danach.

### 1.1 Linienübersicht mit Problemliste (eingebaut)

![Linienübersicht mit künstlich erzeugten Problemen](bilder/linienuebersicht.png)

Abweichend vom Vorschlag unten gehören alle Fahrzeuge mit gleicher Fracht und gleichen Stationen zu einer Linie, auch wenn sie ihre Aufträge nicht teilen. Im Spielstand vom 31.12. teilte kein Fahrzeug seine Aufträge.

Ein Fenster zeigt alle Linien statt einzelner Fahrzeuge. Eine Linie sind alle Fahrzeuge mit gemeinsamen Aufträgen, das kennt das Spiel schon.

| Linie | Fahrzeuge | Gewinn im Jahr | Auslastung | Wartet am Start | Hinweis |
| --- | --- | --- | --- | --- | --- |
| Erz Haverlahwiese–Salzgitter | 5 Lkw | 480 k€ | 94 % | 300 t | Lager voll: 2 Lkw mehr |
| Post Peine–Hannover | 2 Lkw | −12 k€ | 21 % | 4 Säcke | macht Verlust |

*(Beispielwerte)*

- Mit **+** und **−** kommt ein Fahrzeug dazu oder geht ins Depot zum Verkauf.
- Ein Klick auf den Hinweis springt zur Stelle auf der Karte.
- Hinweise kommen bei Verlust, vollem Lager, drohendem Rückbau eines Werks, schlechter Bewertung und alten Fahrzeugen.

### 1.2 Linien-Assistent (Aufwand: groß)

Quelle anklicken, Ziel anklicken, fertig. Der Assistent zeigt vorher, was es kostet und bringt:

> **Erz: Haverlahwiese → Salzgitter**, 33 Felder, rund 1.100 t im Jahr
> 5 Lkw samt Strecke rund 1,0 Mio. € · erwarteter Gewinn rund 550 k€ im Jahr · bezahlt nach etwa 1,9 Jahren
> [Lkw] [Zug] [Schiff]  **[Linie anlegen]**

- **Stufe 1:** Haltestellen, Strecke und Depot baust du selbst. Der Assistent kauft Fahrzeuge, rüstet sie um und gibt Aufträge.
- **Stufe 2:** Er setzt auch Haltestellen und Depot. Die Strecke bleibt immer deine Aufgabe, denn das ist der Kern des Spiels.
- Er nutzt die vorhandenen Spielbefehle. Das Spielstandformat bleibt dadurch gleich.

### 1.3 Kleine Verbesserungen (Aufwand: je klein bis mittel)

- **Pipette (Taste Q):** übernimmt das Bauwerkzeug von dem Feld unter der Maus, etwa Gleisart, Bahnhof oder Autobahn.
- **Kamera-Lesezeichen:** Strg+1 bis 4 merkt sich einen Ort, Alt+1 bis 4 springt hin.
- **Kartenansichten auf Knopfdruck:** ungenutzte Förderung, Einzugsgebiete, Stufe und Auslastung der Werke.
- **Rückgängig (Strg+Z):** nimmt den letzten Bauschritt für kurze Zeit zum vollen Preis zurück. Das ist die aufwendigste der vier Ideen, weil sie einen neuen Spielbefehl braucht.

## 2. Wirtschaft: Ziele, für die sich Geld lohnt

### 2.1 Lieferverträge (eingebaut für Braunschweig, ohne C++)

![Angebote in der Chronik](bilder/liefervertraege.png)

Anders als unten vorgeschlagen kommt die Anzahlung erst mit der ersten Lieferung, sonst könnte man zusagen, kassieren und nie liefern. Auch die Zeit läuft erst ab dann. Auf deinen Wunsch spielen Verträge nur eine kleine Rolle: zwei Angebote, ein Vertrag zur Zeit, halb so hohe Prämien, sie werden nicht größer. Verträge, um die zwei Firmen wetteifern, gibt es nicht. Das Skript steckt fest im Szenario, laufende Spielstände lassen sich nicht nachrüsten. Es folgt der ursprüngliche Vorschlag.

Werke bieten Verträge an, du wählst aus:

> **Stahlwerk Salzgitter** braucht 3 Jahre lang je 1.000 t Erz.
> Bei Zusage: 50 k€ · je erfülltem Jahr: 100 k€ · am Ende: 300 k€ und das nächste Angebot wird größer
> Verfehlst du ein Jahr, entfällt dessen Prämie. Eine Strafe gibt es nicht.

- Immer drei Angebote: eines nah, eines weit, eines für Eiliges oder für ein Werk, das noch niemand beliefert.
- Zu zweit gibt es gemeinsame Verträge und solche, um die beide wetteifern.
- **Realistischer**, weil echte Spediteure von Verträgen leben. **Belohnend**, weil jeder Vertrag ein Ziel mit Ende hat.
- Die Beträge sind Startwerte. Zum Vergleich: Eine Erzlinie verdient heute rund 590 k€ im Jahr.

Die Skript-Schnittstelle des Spiels kann Lieferungen je Werk und Firma zählen, Fragen stellen, Ziele anzeigen und Geld gutschreiben. Zu prüfen ist, ob sich das Skript fest in unsere Szenarien einbauen lässt und ob es in laufende Spielstände nachrüstbar ist. Ich rechne vorerst nur mit neuen Spielen.

### 2.2 Regionale Großprojekte (eingebaut für Braunschweig, ohne C++)

Für volle Konten, in mehreren Etappen, zu zweit auch gemeinsam. Vorbilder gibt es in jeder Region:

| Karte | Projekt | Etappen |
| --- | --- | --- |
| Braunschweig | Mittellandkanal | Hannover–Peine, Braunschweig, Wolfsburg, dann 2.000 t Fracht per Schiff |
| Braunschweig | Autobahn A2 | Hannover–Braunschweig, dann Magdeburg |
| Nordsee | Seehafen für das Hinterland | Hafen, Bahnanschluss, 5.000 t Umschlag |
| Steiermark | Erzbahn vom Erzberg | Strecke nach Leoben, dann Erz für das Stahlwerk |

Jede Etappe bringt Geld und Ansehen bei den Städten, der Abschluss eine bleibende Belohnung, etwa eine höhere Werksstufe an der Strecke. Kanäle fehlen auf den Karten bisher ganz, das Bauen wäre also echte neue Arbeit.

### 2.3 Städte versorgen (eingebaut für Braunschweig, ohne C++)

![Stadtfenster und Seite in der Chronik](bilder/staedte_versorgen.png)

Güter verlangt das Spiel nur in größeren Städten, denn kleine Orte haben keine Läden, die sie annehmen. Es folgt der ursprüngliche Vorschlag.

Städte bekommen fünf Stufen wie die Industrie. Wer Fahrgäste, Post und Güter bringt, lässt die Stadt schneller wachsen. Das Stadtfenster zeigt, was für die nächste Stufe fehlt. Güter bekommen damit einen sichtbaren Zweck, und aus dem Wachstum entstehen neue Fahrgäste.

### 2.4 Unterhalt für Strecken: vorerst nicht

Das Spiel hat dafür einen fertigen Schalter. Ich rate davon ab, ihn jetzt einzuschalten:

- Die Kosten steigen überproportional mit der Netzgröße. Das bestraft genau das Weiterbauen, das fehlt.
- Es träfe vor allem Züge, die du gerade erst gestärkt hast.

Wenn es nach 2.1 und 2.2 immer noch zu viel Geld gibt, wäre ein kleiner Unterhalt nur für Autobahnen und Flughäfen der nächste Schritt.

## 3. Logistik: mehr als von A nach B

| Idee | Was du davon hast | Aufwand |
| --- | --- | --- |
| **Lagerhalle** als Stationsfeld | zählt als 500 statt 100 Einheiten Lager; aus einer Haltestelle wird ein Umschlagplatz | klein bis mittel |
| **Kühlhaus und Kran** | Getreide und Vieh verderben langsamer, Schiffe und Züge laden schneller | mittel |
| **Automatischer Abstand** | Fahrzeuge einer Linie fahren nicht mehr im Pulk, Stationen werden gleichmäßiger bedient | mittel |
| **Zweiter Rohstoff als Bonus** | Kohle im Stahlwerk bringt 25 % mehr Stahl; ohne Kohle läuft alles wie heute | mittel, nur neue Szenarien |
| **Ganze Züge ersetzen** | ein Musterzug, alle Züge der Linie werden danach umgebaut | groß |

- Am meisten bringt der automatische Abstand. Bahnhöfe mit Fahrgästen lagen bei 20 bis 32 % Bewertung, weil Züge zu selten kamen. Ein gleichmäßiger Takt hilft dort, ersetzt aber keine zusätzlichen Züge.
- Die Lagerhalle braucht kein neues Spielstandformat, weil das Spiel die Kapazität schon heute aus den Stationsfeldern berechnet.
- Abstand und Zugersatz gibt es fertig in [JGR's Patch Pack](https://github.com/JGRennison/OpenTTD-patches), ebenfalls GPL v2. Übernehmen ist erlaubt, aber nicht kostenlos: Der Code dort weicht stark von unserem ab.

## 4. Grafik

Alle Bilder stammen aus dem echten Spiel mit deinem Spielstand und der heutigen Grafik. Ein Prototyp außerhalb des Projekts hat sie erzeugt, ergänzt ist nur die Beschriftung. Der Code dazu liegt in [prototyp_grafik.patch](prototyp_grafik.patch), er ist zum Ausprobieren gedacht und nicht zum Einbau.

### 4.1 Jahreszeiten (eingebaut, mit dünnem Schnee)

![So sieht es jetzt im Spiel aus](bilder/jahreszeiten_eingebaut.jpg)

Felder und Forste machen jetzt mit, Hauswände bleiben sauber, und das Aussehen wechselt jeden halben Monat ein Stück. Dächer bleiben schneefrei. Es folgt der ursprüngliche Vorschlag mit den Bildern des Prototyps.

![Derselbe Ort in Frühling, Sommer, Herbst und Winter](bilder/jahreszeiten.jpg)

Das meiste ist schon da. OpenGFX2 High Def enthält Schneeboden in vier Stufen, und fast alle Laubbaumarten haben Bilder mit buntem Laub und kahlen Ästen. Im normalen Spiel erscheinen sie nur bei absterbenden Bäumen. Dazu kommt ein leichter Farbton für das Gras.

- **Tempo:** Braunschweig, Nordsee und Steiermark wechseln alle 5 Minuten die Jahreszeit, Deutschland und Niedersachsen alle 15.
- **Nur Anzeige:** keine Wirkung auf das Spiel, also auch kein Risiko im Mehrspieler. Jeder kann sie für sich abschalten.
- **Noch offen:** Dächer und Felder bleiben im Winter schneefrei, der Forstbetrieb (Industrie) hat eigene Bäume, und der Übergang braucht Zwischenstufen. Manche hellen Hauswände bekommen im Prototyp Schneeflecken.

Später könnten Jahreszeiten auch zählen, etwa mehr Getreide im Herbst und mehr Kohlebedarf im Winter. Das würde ich erst nach den Verträgen angehen.

### 4.2 Schatten (Aufwand: mittel bis groß)

![Braunschweig ohne und mit Schatten](bilder/schatten.jpg)

Gebäude, Bäume und Fahrzeuge werfen weiche Schatten nach links, passend zum Licht in den vorhandenen Grafiken. Die Wirkung ist dezent, am deutlichsten an hohen Häusern und frei stehenden Bäumen.

- **Rechenzeit:** Der einfache Prototyp braucht rund 12 Millisekunden zusätzlich, um ein ganzes Bild von 1720 × 1120 Pixeln neu zu zeichnen. Bei 60 Bildern je Sekunde stehen knapp 17 zur Verfügung. Für den Einbau müssen die Schatten deshalb vorberechnet werden.
- **Noch offen:** Schatten fallen nur auf den Boden, nicht auf andere Häuser, und fehlen an Hängen mit Fundament.

### 4.3 Beides zusammen

![Heute und mit Sommer und Schatten](bilder/heute_und_sommer.jpg)

### 4.4 Weitere Möglichkeiten

| Idee | Einschätzung |
| --- | --- |
| Regen, Schneefall, Nebel als leichte Überlagerung | lohnt sich nach den Jahreszeiten, Aufwand klein bis mittel, abschaltbar |
| Detailreichere Züge und Lkw | sinnvoll, weil der Boden feiner gezeichnet ist als die Fahrzeuge; erst passende freie Grafiken suchen und dir im Spiel zeigen |
| Tag und Nacht | nicht empfohlen: Ohne beleuchtete Fenster für alle Gebäude wird es nur dunkel und schlechter lesbar |
| Neuer Grafikstil oder 3D | nicht empfohlen, ModernGFX hat gezeigt, dass der Originalstil besser passt |

## Reihenfolge

| Etappe | Inhalt | Woran wir merken, dass es wirkt |
| --- | --- | --- |
| A | Jahreszeiten, Linienübersicht mit Problemliste | Du findest eine Verlustlinie ohne Suche |
| B | Lieferverträge, Städte versorgen | Auch nach Jahr 13 wird noch gebaut |
| C | Großprojekte, Lagerhalle, automatischer Abstand | Mehr als 10 Werke bedient, mindestens ein Projekt fertig |
| D | Linien-Assistent, Schatten | Eine neue Linie braucht zwei Fenster statt sieben |
| Später | Zweiter Rohstoff, Musterzug, Rückgängig, Wetter | |

Etappe A macht das Spiel sofort schöner und übersichtlicher, ohne das Gleichgewicht anzutasten. B ist für den Spielspaß am wichtigsten und sollte direkt folgen. Nach jeder Etappe einmal spielen, bevor die nächste beginnt.

**Technik:** Jahreszeiten, Schatten, Linienübersicht und Assistent brauchen C++, ebenso Lagerhalle und Abstand. Das wären neue Ausnahmen von der Regel in `CLAUDE.md`. Was das Spielgeschehen ändert, verlangt wie bisher denselben Build bei allen Mitspielern und einen Mehrspielertest.

## Was du entscheiden musst

Entschieden am 01.01.2027: Etappe A zuerst, dünner Schnee. Verträge nur mit Prämien, wie empfohlen.

1. **C++:** Sind die Ausnahmen auch für Schatten, Assistent, Lagerhalle und Abstand in Ordnung?
