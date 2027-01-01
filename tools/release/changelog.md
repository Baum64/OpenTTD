# Änderungen je Version

Der Abschnitt zur Version steht automatisch in den Release-Hinweisen (`release-deutschland.yml`).

## v0.71

**Lagerhallen (alle Karten, auch in laufenden Spielen)**
- Neuer Knopf „Lagerhalle“ in den Bauleisten für Straße, Bahn und Hafen, mit vier Gebäuden zur Auswahl. Eine Halle muss an eine eigene Station grenzen und kostet 149 k€ je Feld.
- Sie fasst 500 Einheiten je Frachtart zusätzlich. Was in der Halle liegt, verschlechtert die Bewertung nicht. Fahrgäste, Post und Vieh haben nichts davon.

**Automatischer Abstand (alle Karten, auch in laufenden Spielen)**
- Neuer Knopf „Abstand“ in der Linienübersicht (Strg+L): Fährt ein Fahrzeug zu dicht hinter dem vorigen, wartet es kurz, statt im Pulk hinterherzufahren. In Tests verdienten die meisten Buslinien damit deutlich mehr.
- Die Linienübersicht weist darauf hin, wenn Fahrzeuge im Pulk fahren oder eine Lagerhalle helfen würde.
- Linien, die auf volle Ladung warten, brauchen ihn nicht. Müssten andere Fahrzeuge warten, geht die freie Strecke vor.

**Großprojekte (Karte Braunschweig, auch in Spielen aus v0.7)**
- Neue Seite in der Chronik: Baut in Etappen den Mittellandkanal oder die Autobahn A2, freiwillig und ohne Zeitdruck. Mehrere Firmen können mitmachen und teilen sich die Prämie.
- Jede Etappe bringt Geld und Ansehen. Ist ein Projekt fertig, wachsen seine Städte dauerhaft schneller.

**Weniger Schwund**
- Erz, Kohle, Stahl und andere haltbare Fracht geht nicht mehr verloren, nur weil eine Station schlecht bewertet ist. Es bleibt bei etwa 1 % im Monat (Getreide 10 %, Güter 5 %).

## v0.7

**Schiffe (Karten Braunschweig, Nordsee, Steiermark, nur in neuen Spielen)**
- Schiffe kosten viermal so viel, Häfen sechzehnmal, der Betrieb das Doppelte. Bisher war ein Schiff oft schon nach wenigen Minuten bezahlt.
- Laufende Spiele behalten ihre Preise.

**Jahreszeiten**
- Die Landschaft wechselt mit dem Kalender: buntes Laub im Herbst, dünner Schnee im Winter, frisches Grün im Frühling. Eine Jahreszeit dauert auf den Karten Braunschweig, Nordsee und Steiermark 5 Minuten, sonst 15.
- Das ändert nur die Grafik. Abschalten: Einstellungen → Oberfläche → Kartenansichten → „Jahreszeiten in der Landschaft“.

**Städte versorgen (Karte Braunschweig, nur in neuen Spielen)**
- Jede Stadt hat fünf Stufen. Wer Passagiere, Post und in größeren Städten auch Güter bringt, hebt die Stufe, und die Stadt wächst schneller.
- Das Stadtfenster zeigt, was für die nächste Stufe fehlt. Kommt 12 Minuten lang zu wenig an, fällt die Stadt eine Stufe. Zu zweit zählt, was beide bringen.

**Lieferverträge (Karte Braunschweig, nur in neuen Spielen)**
- Ein kleines Zubrot: Werke bieten in der Chronik Verträge an. Wer dreimal innerhalb von je 12 Minuten eine Menge liefert, bekommt Prämien. Strafen gibt es nicht.
- Es läuft immer nur ein Vertrag je Firma.

**Linienübersicht**
- Neues Fenster mit allen Linien (Strg+L oder Menü der Finanzen): Gewinn, Auslastung, wartende Fracht und ein Hinweis, was nicht stimmt. Zum Beispiel Verlust, volles Lager, verirrte oder zu alte Fahrzeuge.
- „+ Fahrzeug“ kauft ein weiteres Fahrzeug im nächsten Depot und schickt es los. „- Fahrzeug“ schickt eines ins Depot, ein zweiter Klick verkauft es, sobald es dort steht.

**Oberfläche**
- Die Meldung zur kurzen Landebahn erklärt jetzt, was sie bedeutet: Düsenflugzeuge stürzen auf kleinen Flughäfen viel häufiger ab.
- Die Kaufliste für Fahrzeuge öffnet mit bis zu sieben statt fünf Zeilen.

## v0.6

**Neue Karten**
- Nordsee: Ostfriesland bis Lübeck mit Hamburg, Bremen und Bremerhaven, dazu viele Dörfer mit Höfen und Mühlen. Fünf Bohrinseln, Häfen für Erz, Holz und Kohle und Werke am Wasser sorgen für Seehandel.
- Steiermark: Graz und Umgebung, die kleinste Karte, mit Erz, Kohle, Holz und Landwirtschaft.
- Beide haben denselben Maßstab und dieselben Preise wie Braunschweig. Sie sind noch nicht lange angespielt.

**Industrie**
- Werke verarbeiten nicht mehr beliebig viel. Es gibt fünf Stufen, von 1.000 bis 16.000 Einheiten je Fracht in 12 Minuten.
- Lieferst du viel, steigt das Werk auf. Bleibt die Fracht zwei Wirtschaftsjahre (24 Minuten) weitgehend aus, wird es zurückgebaut. Schließen muss deshalb keines.
- Ist das Lager eines Werks voll, bekommst du nur noch ein Viertel der Bezahlung. Stufe, Lager und Auslastung stehen im Fenster des Werks.

**Züge**
- Züge fahren 25 % schneller und haben 25 % mehr Leistung. Das lohnt sich vor allem auf längeren Strecken.

**Karte Braunschweig**
- Drei Kohlebergwerke am Kartenrand, an Elbe, Aller und Weser. Von dort kannst du Kohle mit dem Schiff holen. Nur in neuen Spielen.

**Oberfläche**
- Große Beträge stehen kurz da, zum Beispiel „12,4 k€“ oder „1,9 Mio. €“.
- Die Fenster für Bahnhof, Haltestelle, Hafen und Flughafen zeigen die Baukosten.

**Gut zu wissen**
- Host und Mitspieler brauchen beide v0.6.
- Spielstände aus älteren Versionen laufen weiter. Industriestufen und schnellere Züge gelten auch dort.

## v0.5.1

**Karte Braunschweig**
- Der Grafikstil ist wieder der alte, näher am Original. Die größeren Symbole der Oberfläche bleiben.
- Gelände, Städte und Industrie sind wieder wie vor v0.5. Autobahn und neue Bezahlung bleiben.
- Die Autobahn wählst du jetzt mit einem Knopf in der Straßenbau-Leiste (Taste 0) und ziehst sie direkt über eine vorhandene Straße, auch über Brücken und durch Tunnel. Abreißen ist nicht mehr nötig.

**Geld**
- Die Währung ist jetzt Euro, und alle Beträge sind dreißigmal so groß wie bisher in Pfund. Am Spiel selbst ändert sich nichts.
- Zeigt dein Spiel noch Pfund: Spieleinstellungen → Währung → Euro.

**Bahnhöfe**
- Das Einzugsgebiet ist 5 statt 4 Felder groß. Das gilt auf allen Karten, auch in alten Spielständen.

**Alle Karten**
- Die Karten ohne Industrie sind nicht mehr dabei. In der Liste steht jede Region nur noch einmal.
- Die Kaufliste für Fahrzeuge öffnet mit bis zu fünf statt drei Zeilen.
- Die Oberfläche ist rund ein Viertel kleiner und verdeckt weniger von der Karte. Ändern: Spieleinstellungen → „Oberflächengröße“.

**Gut zu wissen**
- Host und Mitspieler brauchen beide v0.5.1.
- Für den alten Stil ein neues Spiel beginnen. Spielstände aus v0.5 laden mit einem Hinweis auf eine fehlende NewGRF und sind zuerst pausiert.
- Karten nicht zusätzlich in den eigenen Spielordner kopieren, sonst stehen sie doppelt in der Liste.

## v0.5

**Karte Braunschweig**
- Neuer, moderner Grafikstil (ModernGFX) und eine Oberfläche mit größeren, klareren Symbolen (U&GUI). LKW, Züge und Schiffe haben noch die alte Grafik.
- Autobahn als neue Straßenart: Busse und LKW fahren darauf bis zu 50 % schneller, der Bau kostet das Dreifache. Lohnt sich auf langen Strecken.
- Waren werden realistischer bezahlt: Es gibt einen Grundbetrag, und ab 100 Feldern wächst die Bezahlung langsamer. Fahrgäste und Post bleiben wie bisher.
- Städte, Industrie und Wald sind neu gebaut.

**Alle Karten**
- Stationen haben ein begrenztes Lager: 200 Einheiten plus 100 je Stationsfeld und Frachtart. Ist es voll, kommt nichts mehr dazu.
- Wartende Fracht geht nach und nach verloren, Fahrgäste schnell, Kohle und Erz kaum.

**Gut zu wissen**
- Host und Mitspieler brauchen beide v0.5.
- Spielstände aus v0.4 behalten Grafik und Bezahlung. Das begrenzte Lager gilt auch dort.
