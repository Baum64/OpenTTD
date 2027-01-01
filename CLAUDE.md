# Logistikspiel Deutschland auf Basis von OpenTTD

Ziel: Logistik- und Infrastrukturspiel mit echten Städten, zuerst Deutschland, später Europa.
Eigener Branch: `deutschland-karte` (abgezweigt von OpenTTD `37bd2743be`, Version 17.0 in Entwicklung).

## Regeln
- Antworten und Dokumentation auf Deutsch. C++-Code nach `CODINGSTYLE.md`.
- C++-Code vorerst nicht ändern. Falls nötig, vorher begründen. Bisherige Ausnahmen: Tempo auf der Autobahn, WASD-Steuerung,
  Tastenmenü, Tasten in Hilfetexten, Bauverbot in Naturschutzgebieten, automatische Wartung, Lager an Stationen,
  Höhe der Kaufliste, automatische Größe der Oberfläche, Autobahn direkt über Straßen bauen und ihr Knopf in der Straßenbau-Leiste,
  Einzugsgebiet der Bahnhöfe, Euro als Währung, Tempo und Leistung der Züge,
  Beträge in k€, Baukosten in den Stationsfenstern, Ausbaustufen der verarbeitenden Industrie, Jahreszeiten, Linienübersicht, Lagerhallen, automatischer Abstand.
- Nur Daten und Grafiken mit GPL-v2-verträglicher Lizenz, keine Originaldateien aus Transport Tycoon Deluxe.
- Kleine Commits, kein Push. Nichts an OpenTTD einreichen: Das Projekt lehnt KI-Beiträge ab (`AGENTS.md`).
- Befehle mit sudo führt der Nutzer selbst aus.
- Anfragen an Webdienste mit allgemeinem User-Agent, ohne persönliche Daten.

## Bauen und testen
System: openSUSE Tumbleweed. VS Code läuft als Flatpak mit eigenen Bibliotheken und eigenem `/tmp`.
`build/` gehört zum Hostsystem. Im VS-Code-Terminal deshalb `flatpak-spawn --host` voranstellen,
sonst passen die Bibliothekspfade nicht zusammen.

```bash
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo   # nur beim ersten Mal
ninja -C build
ctest --test-dir build -j 10      # die regression-Tests brauchen ein Grafikpaket
cd build && ./openttd
```

Grafik: OpenGFX 8.0 (GPL v2) in `~/.local/share/openttd/baseset/`.

## Release für Mitspieler
Ein gepushter Tag `deutschland-v*` startet `.github/workflows/release-deutschland.yml`: Pakete für Linux und Windows
(x64) bauen, mit `tools/release/paket_ergaenzen.sh` Szenarien und OpenGFX2 High Def 0.9 hineinlegen, Release
anlegen. Die Grafik (389 MB) nie ins Repository aufnehmen: GitHub lehnt Dateien über 100 MB ab.
Linux hat Vorrang: Das Release erscheint mit dem Linux-Paket, Windows reicht der Ablauf danach nach. Scheitert Windows, bleibt
das Release mit Linux bestehen.
Den Push macht der Nutzer selbst:

```bash
git push fork deutschland-karte
git tag deutschland-v0.1 && git push fork deutschland-v0.1
```

- Actions müssen im Fork einmalig auf GitHub eingeschaltet sein (Reiter „Actions“).
- Startet nach dem Push kein Lauf: Auf der Actions-Seite nachsehen. GitHub hielt die Abläufe im Fork am 30.12.2026 wegen der Nutzung
  an; der Nutzer schaltet sie dort wieder ein, danach den Tag löschen und neu pushen.
- Der Tag wird zur Versionskennung, höchstens 32 Zeichen, nur ein Tag je Commit. Host und Mitspieler brauchen
  dasselbe Release, ein eigener Build desselben Commits passt nur, wenn der Tag dort lokal vorhanden ist.
- Releases nicht von Hand auf GitHub veröffentlichen: Das startet den ursprünglichen `release.yml`, der zu den Servern
  von OpenTTD hochladen will.
- Neue Szenarien für Spieler in der Liste `SZENARIEN` im Skript ergänzen.
- Vor jedem Tag einen Abschnitt `## vX.Y` in `tools/release/changelog.md` schreiben, kurz und für Spieler. Er kommt automatisch in die Release-Hinweise.

## Fest eingebaute NewGRFs
Alle Pakete liegen in `media/newgrf/`, Herkunft und Lizenz in der README dort. Der Build kopiert sie nach `build/newgrf/`.
Zwei Listen: `newgrf.cfg` für `braunschweig*` (16 Pakete), `newgrf_klassisch.cfg` für Deutschland und
Niedersachsen (die ersten zwölf Pakete der folgenden Aufzählung). `newgrf_einsetzen.py` wählt nach dem Namen der Karte.
- OpenGFX+: Landscape 1.1.2, Trees 0.8.0, Industries 0.3.5, Stations 1.0, Airports 0.5.0, Trains 0.3.0,
  Road Vehicles 0.4.1, Towns 1.
- Eigenes 13. Paket „Flughafenpreise“ 1.1 (Quelle und Bau: `tools/preise/flughafen/`): Flughafenbau × 8,
  Betriebskosten der Flugzeuge × 4. Bisher nur in den
  Szenarien `braunschweig*` enthalten, die übrigen sind älter.
- Eigenes 14. Paket „Transportkosten“ 1.3 (`tools/preise/logistik/`), nur in `braunschweig*`, `nordsee*` und `steiermark*`, siehe „Transportkosten“.
  Preise nie in einem veröffentlichten Paket ändern, sondern ein neues anlegen: Alte Spielstände bekämen sonst neue Preise.
- Reine Preispakete am Ende der Liste setzt `newgrf_einsetzen.py` auch in fertige Industrie-Szenarien ein (Namen angeben).
- Dazu SHARK 1.0 (Schiffe), Industrial Stations Renewal 1.0.2, Industrial Trackset 1.5, ISR Rail & Road Depots 0.2.
- Beide Listen: Reihenfolge, Prüfsummen, Parameter. Für neue Spiele ohne Szenario muss der Abschnitt
  `[newgrf]` in der eigenen `openttd.cfg` stehen, denn der C++-Code kennt keine Vorauswahl.
- Parameter immer angeben: Aus der `openttd.cfg` übernimmt das Spiel keine Voreinstellungen. Mit leeren Werten fehlen
  alle Züge und Straßenfahrzeuge.
- `newgrf_einsetzen.py` nur für Szenarien ohne Industrie. In fertigen Industrie-Szenarien passen die Frachtfächer der
  Werke nicht mehr, das Stahlwerk erzeugt dann nichts. Deshalb mit `industrie_bauen.py` neu bauen.
- Industries verschiebt Frachtnummern (Stahl ist nicht mehr 9). In Skripten das Kürzel (`STEL`) verwenden. Die
  Industrienummern bleiben gleich.
- Wagen und Lkw sind umrüstbar und fassen ab Werk eine Standardfracht. Beim Kauf auf die Fracht umrüsten.

### Grafikstil (Stand 30.12.2026)
Alle Karten nutzen OpenGFX+. Braunschweig hat zusätzlich U&GUI 2.2 (größere, klarere Symbole, GPL v2).
- Verworfen: ModernGFX 0.1.0, nur in v0.5 enthalten. Dem Nutzer war es zu grell, unnatürlich und zu wenig detailreich. Grafik nahe am
  Original halten, einen neuen Stil erst mit Bildern zeigen und absprechen.
- Die Karte Braunschweig ist wieder die von vor v0.5 (Commit 32b8930281), mit Autobahn 1.1 und U&GUI. Gelände und 87 Städte unverändert.
- Spielstände aus v0.5 laden ohne ModernGFX: Hinweis auf fehlende NewGRF, das Spiel ist pausiert, die Häuser kommen aus OpenGFX2 High Def.
- Danach bestanden: Industrie-, Schutz-, Wartungs-, Lager-, Umlade-, Bezahl- und Autobahntest, ctest 105/105. Schiffs-, Liefer-, Zug- und
  Flugtest laufen durch.
- `industrietest.py` vergleicht mit `cache/industrie_<Region>/industrie_ergebnis.json`. Wer ein altes Szenario zurückholt, braucht auch die alte
  Liste, sonst meldet der Test fehlende Werke. Für diese Karte ist sie aus dem Szenario nachgetragen.
- Bildschirmfotos per gdb nur mit `SC_ZOOMEDIN`: `SC_VIEWPORT` liest den Bildpuffer, der zwischen zwei Bildern leer sein kann, und stürzt oft ab.

## Steuerung
- `gui.wasd_scrolling` (ab Werk an, nur mit SDL- und Windows-Treiber, siehe `WITH_WASD_SCROLLING`): W, A, S, D bewegen
  die Karte, mit Umschalttaste schneller. Tastenkürzel auf diesen Buchstaben sind dann gesperrt (`HandleKeypress` in
  `src/window.cpp`), Strg-Kombinationen nicht.
- Die Ersatztasten sind Standard im Code, eine vorhandene `~/.config/openttd/hotkeys.cfg` hat Vorrang: Land anheben E,
  einebnen G, Dynamit K, Autogleis H, Signale J, Auftrag überspringen Punkt. Die Datei nur bei geschlossenem Spiel von
  Hand ändern.
- Tastenmenü (`src/hotkeys_gui.cpp`, Einstellungsmenü → „Tastenbelegung“): ändert die Tasten im Spiel und speichert sofort.
  Rot = Konflikt: gleiche Liste, zwei überall wirksame Tasten oder durch WASD gesperrt. Teilt sich ein Fenster die Taste
  mit einem überall wirksamen Befehl, ist das nur ein Hinweis, denn das offene Fenster hat Vorrang.
- Hilfetexte nennen die belegten Tasten, gesperrte nicht. `Window::GetWidgetHotkeys` ordnet sie zu: ab Werk gilt
  Tastennummer = Nummer der Schaltfläche. Fenster mit eigenen Nummern (Hauptleisten, Aufträge, Auswahlfenster,
  Transparenz) überschreiben die Funktion, sonst erscheint die falsche Taste.
- Neuer Tastenbefehl: Namen in `src/table/hotkey_names.h` und beiden Sprachdateien ergänzen, sonst schlägt
  `src/tests/test_hotkeys.cpp` fehl. In `german.txt` heißt der Platzhalter `{STRING}`, auch wo Englisch `{RAW_STRING}` hat.

## Oberfläche
- Kaufliste (`src/build_vehicle_gui.cpp`): öffnet mit bis zu 7 Zeilen, wenn es so viele Fahrzeuge gibt, sonst mit 3. Kleiner ziehen geht. Eine vom
  Spieler gespeicherte Standardgröße hat Vorrang.
- Automatische Größe (`GetAutomaticScale` in `src/gfx.cpp`): Bezug 800 × 600 statt 640 × 480, damit weniger Karte verdeckt ist. Fenster 2048 × 1080:
  175 statt 225 %. Unter 200 % nimmt das Spiel die kleineren Symbole. Der Regler in den Spieloptionen hat Vorrang.

## Linienübersicht (Stand 01.01.2027, ab v0.7)
`src/line_gui.cpp`, Strg+L oder Menü der Finanzen. Auf Wunsch des Nutzers, erster Teil des Konzepts in `docs/konzept/modernisierung.md`.
- Eine Linie = gleiche Fahrzeugart, Fracht und Stationsfolge (`LineKey`), auch ohne geteilte Aufträge: Im Spielstand vom 31.12. teilte kein Fahrzeug
  seine Aufträge, 15 Fahrzeuge sind dort 4 Linien.
- Auslastung: Mittel der fahrenden Fahrzeuge über höchstens 180 Wirtschaftstage, nur auf dem eigenen Rechner gesammelt, nicht gespeichert.
- Hinweise nach Wichtigkeit in `LineHintType`, neue dort an der passenden Stelle einfügen. Schwellen stehen als Konstanten am Anfang der Datei.
- „+“ nutzt den neuen Befehl `AddVehicleToLine` (`src/vehicle_cmd.cpp`): kopiert mit geteilten Aufträgen im nächsten Depot und startet. Host und Mitspieler
  brauchen denselben Build. „-“ nutzt vorhandene Befehle und verkauft nie von selbst.
- Geprüft auf einer Kopie des Spielstands vom 31.12.: Kaufen, Ins-Depot-Schicken, alle Spalten; neun der zehn Hinweise mit künstlichen Werten. Netzwerk auf einem Rechner
  (Server und ein Mitspieler, rund 20 Sekunden, drei Käufe) ohne Abweichung. Fluglinien erscheinen richtig (Spielstand vom 01.01.).

### Automatischer Abstand (Stand 01.01.2027, ab v0.71)
Knopf „Abstand“ in der Linienübersicht, Etappe C des Konzepts. Der Kern steht in `src/line.cpp`, Host und Mitspieler brauchen denselben Build.
- An der Station der Linie mit der kleinsten Nummer wartet ein fertig beladenes Fahrzeug, bis seit der letzten Abfahrt „Umlaufzeit geteilt durch Zahl der Fahrzeuge“
  vergangen ist. Umlaufzeit = Median der gemessenen Umläufe ohne Wartezeit. Höchstens 60 Wirtschaftstage (2 Minuten) je Halt.
- Kein Warten, wenn andere dahinter festsitzen könnten (`IsHoldingUpOthers`): stehende Züge im Umkreis von 20 Feldern, stehende Fahrzeuge anderer Linien im Umkreis
  von 4, anfliegende Flugzeuge. Deshalb bleibt der Takt an vollen Haltestellen ungleichmäßiger.
- Nicht für Linien mit voller Ladung oder Entpulken. Der Schalter gilt für alle Fahrzeuge der Linie, gekaufte und erneuerte übernehmen ihn.
- Gespeichert als `VehicleFlag::KeepDistance` und drei benannte Felder je Fahrzeug, ohne neue Nummer des Spielstandformats. Alte Spielstände laden mit „aus“.
- Gemessen auf Kopien von drei Spielständen, je sechs Startwerte, rund 3 Wirtschaftsjahre nach dem Einpendeln. Streuung = Abweichung der Abfahrten vom Mittel:

| Linie | Fahrzeuge | Streuung ohne | mit | Gewinn |
| --- | --- | --- | --- | --- |
| Bus Wolfenbüttel | 3 | 93 % | 18 % | +59 % |
| Bus Wolfenbüttel | 2 | 77 % | 34 % | +60 % |
| Bus Hannover Abzweigung | 4 | 138 % | 102 % | +49 % |
| Bus Reinbek | 2 | 67 % | 33 % | +37 % |
| Bus Wolfenbüttel (anderer Spielstand) | 5 | 135 % | 67 % | +28 % |
| Bus Wolfenbüttel (anderer Spielstand) | 2 | 89 % | 59 % | −3 % |
| Zug Langenhagen | 2 | 24 % | 12 % | +5 % |
| Flugzeug Hannover | 7 | 36 % | 10 % | −2 % |

- `netztest.py niedersachsen … --pendeln --abstand`: keine Blockade mit 2 und 4 Zügen je Linie auf drei Ausweichgleisen und mit 4 und 8 zweigleisig. Bei 8 Zügen
  zweigleisig rund 31 statt 23 Fahrten je Linie und Jahr (je ein Lauf), sonst kein klarer Unterschied.
- Hinweis „Fahren im Pulk“: ab 60 % Streuung der Ankünfte an der ersten Station (`IsLineBunched`), nach zwölf Ankünften, nur ohne Abstand. Nur Anzeige auf dem eigenen Rechner.
- Nicht geprüft: Schiffe mit Abstand, Deutschlandkarte, Bedienung mit der Maus.

## Spielskript: Städte versorgen, Lieferverträge und Großprojekte (nur `braunschweig`, Stand 01.01.2027, ab v0.7)
`bin/game/logistikspiel/` (Squirrel, kein C++), Etappe B des Konzepts. Ein Spiel kann nur ein Skript haben, deshalb steckt alles in einem: `staedte.nut`, `main.nut` und
`projekte.nut` (Großprojekte, Etappe C).

### Städte versorgen
- Fünf Stufen je Stadt. Es zählt, was alle Firmen in zwölf Monaten (12 Minuten) dorthin brachten, in Prozent der Einwohner (`BEDARF`):
  Stufe 2 Passagiere 10, Stufe 3 Passagiere 25 und Post 2, Stufe 4 50/5 und Güter 2, Stufe 5 100/10/5.
- Güter zählen nur, wo ein Bahnhof in der Stadtmitte (Umkreis 5) sie annehmen würde: in Braunschweig am Anfang 8 von 87 Städten, nach 8 Jahren rund 20.
- Wirkung: zusätzliche Häuser über `GSTown.ExpandTown` (`HAEUSER_JE_JAHR`, 2 bis 9 % im Jahr). Nicht `SetGrowthRate`, denn das schaltet das normale
  Wachstum nach Zahl der Stationen ab. Keine Stadt wächst langsamer als ab Werk.
- Abstieg um eine Stufe, wenn zwölf Monate in Folge weniger als 75 % des Bedarfs ankommen. Das Stadtfenster zeigt, was fehlt oder zum Halten nötig ist.
- `staedtetest.py` (künstliche Lieferungen, acht Jahre, danach keine): alle Stufen richtig, Abstieg bis Stufe 1, bestanden. Zuwachs in acht Jahren, je ein Lauf,
  Gruppen zu 17 oder 18 Städten, „ohne“ = `--ohne`:

| Stufe | Häuser mit | Häuser ohne | Einwohner mit | Einwohner ohne |
| --- | --- | --- | --- | --- |
| 1 | −1 % | 0 % | 31 % | 37 % |
| 2 | 8 % | 1 % | 33 % | 33 % |
| 3 | 15 % | 1 % | 54 % | 22 % |
| 4 | 20 % | 0 % | 59 % | 30 % |
| 5 | 32 % | 1 % | 61 % | 22 % |

- Auf Kopien von Spielständen vom 31.12. und 01.01.: Nach einem Jahr stehen die meisten bedienten Städte auf Stufe 2, zwei mit
  Post auf 3, schwach bediente wie Hamburg auf 1. Für 4 und 5 fehlen Güter und Passagiere.
- Laden des Spielstands und Netzwerk (Server und ein Mitspieler, 27 Fahrzeuge, 90 Sekunden) ohne Abweichung. Nicht geprüft: Spielspaß und Höhe der Schwellen im echten Spiel.

### Lieferverträge
Sollen auf Wunsch des Nutzers nur eine kleine Rolle spielen: ein Vertrag zur Zeit, zwei Angebote, kleine Prämien, eine Nachricht nur am Ende. Nicht ausbauen ohne Absprache.
- Ein Vertrag: dreimal je 12 Minuten eine Menge zum Werk liefern, egal woher. Die Zeit läuft ab der ersten Lieferung, Überschuss zählt fürs nächste Ziel. Keine Strafen.
- Menge: 40 % der Förderung der nächsten Quelle, höchstens 1.200. Prämie je Ziel: 6 % des Fuhrlohns (Öl, 322 Felder: 108 k€).
  Anzahlung: halbe Prämie bei der ersten Lieferung, nicht bei Zusage, sonst wäre Zusagen ohne Liefern lohnend. Am Ende noch einmal eine Prämie je erreichtem Ziel.
- Angeboten werden nur Werke, die in den letzten 12 Minuten niemand mit der Fracht beliefert hat. Werte stehen als Konstanten am Anfang von `main.nut`.
- Die Förderung des ersten Monats ist erst nach dem zweiten abrufbar, deshalb kommen die ersten Angebote nach rund zwei Minuten.
- `liefervertragstest.py` (auch `nordsee`, `steiermark`): Zahlungen, Ende, Speichern und Laden, bestanden auf allen drei Karten. Mit der ersten Fassung (drei Verträge)
  zusätzlich geprüft: Mitspieler tauscht im Netzwerk ein Angebot und kündigt, Werk schließt, Firma geht pleite. Nicht geprüft: Bedienung mit der Maus.

### Großprojekte (ab v0.71)
Freiwillig, eines zur Zeit, Seite „Großprojekte“ in der Chronik. Mehrere Firmen können mitmachen und teilen sich die Prämie. Tabelle `PROJEKTE` in `projekte.nut`.
- Mittellandkanal: Hannover–Peine, Peine–Braunschweig, Braunschweig–Wolfsburg, dann 2.000 t Fracht per Schiff in die vier Städte. A2: Hannover–Braunschweig, Braunschweig–Magdeburg.
- Eine Etappe zählt, wenn ein Fahrzeug der Teilnehmer wirklich von Stadt zu Stadt gefahren ist (Stationen bis 20 Felder um die Mitte), bei der A2 zu mindestens 80 % auf
  Autobahn. Hannover–Braunschweig geht schon über Aller und Oker, Peine und Wolfsburg brauchen neue Kanäle.
- Prämien rund ein Drittel der geschätzten Baukosten (billigster Weg auf der Karte, ohne Brücken und Erdarbeiten im Detail): Kanal 140.000, 125.000, 234.000, Prämien
  45.000, 40.000, 75.000, am Ende 100.000. A2: 73.000 und 106.000, Prämien 25.000 und 50.000. Dazu 200 Punkte Ansehen je Etappe und Stadt.
- Bleibend: Die Städte eines fertigen Projekts bekommen 3 % mehr Häuser im Jahr. Aussteigen ist jederzeit möglich, erreichte Etappen bleiben und zahlen nicht doppelt.
- Skript-Version 2. Spielstände mit Version 1 (v0.7) laden und bekommen die Projekte dazu, die A2 nur mit Straßentyp `AUTB`.
- `projekttest.py autobahn|strasse|schiff` mit einem Testprojekt: Autobahn zählt, normale Straße nicht, Schiffsstrecke, Fracht, Zahlung, Ansehen, Speichern und Laden, bestanden.
- Nicht geprüft: die echten Strecken bis zum Ende gebaut, und wie sich die Kosten im Spiel anfühlen. Nordsee (Seehafen) und Steiermark (Erzbahn) fehlen, dort läuft kein Skript.

### Technik
- Das Szenario speichert nur den Namen des Skripts. Nach jedem Neubau (`industrie_bauen.py`, `wald_bauen.py`) als Letztes `skript_einsetzen.py braunschweig_industrie`.
  Laufende Spielstände bekommen es nicht. Das Skript läuft nur beim Host, die Texte kommen mit dem Spielstand zum Mitspieler.
- Spielstände merken sich die Version aus `info.nut`. Ändert sich der Aufbau der gespeicherten Daten, `GetVersion` erhöhen und `Load` alte Daten lesen lassen.
- Seiten nie komplett neu aufbauen: Jeder Befehl kostet einen Tick, und das Fenster der Chronik merkt sich Zeiger auf gelöschte Zeilen bis zum nächsten Bild.

## Jahreszeiten (Stand 01.01.2027, ab v0.7)
`src/season.cpp`, Einstellung `gui.seasons` (ab Werk an). Vom Nutzer gewählt: dünner Schnee, Gras bleibt sichtbar. Nur Anzeige, keine Wirkung auf Spielstand und Mehrspieler.
- 24 Stufen, je ein halber Monat (`_season_looks`). Nur gemäßigtes Klima, nicht im Editor und Hauptmenü.
- Gefärbt wird beim Laden der Sprites (`ApplySeasonToSprite` in `ReadSprite`), nur mit 32-Bit-Grafik. Beim Stufenwechsel werden nur die betroffenen Sprites neu
  geladen, gemessen rund 20 ms für ein Bild von 1080 × 840 Pixeln.
- Was gefärbt wird, bestimmt die Stelle, die zeichnet: alles über `DrawGroundSpriteAt` ist Boden, dazu Straßenbäume und Forste. Gebäude, Dächer und Fahrzeuge bleiben.
- Laubbäume nutzen die vorhandenen Bilder für welkende und kahle Bäume (`GetSeasonalTreeSprite`). Nummern 0x628 bis 0x6B3, sieben Stufen je Art.
- Schneemuster: wiederholt sich je Feld nahtlos. Harte Punkte sahen wie Konfetti aus, deshalb weiche Übergänge.

## Automatische Wartung
- Intervall: `GetNewCompanySettings` (`src/settings.cpp`) ersetzt für neue Firmen Werte, die nicht zur Zeiteinheit des
  Spiels passen, durch die Voreinstellung (Wanduhr: Zug 5, Straße 5, Flugzeug 3, Schiff 12 Minuten). 0 = aus bleibt.
  `OnStartScenario` ruft sie auch auf, weil Szenarien schon eine Firma mit eigenen Werten enthalten.
- Nächstes Depot: Liegt keines im Umkreis von 20 Feldern, fahren Züge, Straßenfahrzeuge und Schiffe ohne Auftrag zum nächsten
  erreichbaren, egal wie weit. Die Fahrt beginnt nur am Tag nach einem Halt (`Vehicle::ShouldSearchDistantDepot`), sonst kämen
  Fahrzeuge auf langen Linien nie an. Flugzeuge nutzen wie bisher den Hangar am Ziel.
- Gilt nicht für Fahrzeuge mit eigenem Depotauftrag und nicht bei ausgeschalteten Pannen.
- Entpulken braucht weiter einen Auftrag, aber kein bestimmtes Depot: „Fahre zu“ → „Nächstes Depot“, dann „Entpulken“.
- Host und Mitspieler brauchen denselben Build, sonst laufen die Spiele auseinander.
- Geprüft am 29.12.2026: Bus und Zug mit Depot in 62 Feldern Abstand (`wartungstest.py`, auch mit 1 Minute Intervall),
  Schiff Glückstadt–Hamburg rund 180 Felder, Entpulken am nächsten Depot auf einer Kopie des Spiels zu zweit.
  Schiffs-, Liefer-, Zug- und Schutztest danach in allen drei Regionen bestanden.

## Tempo und Leistung der Züge (Stand 31.12.2026)
Auf Wunsch des Nutzers, damit sich Züge auf langen Strecken mehr lohnen: `TRAIN_SPEED_PERCENT` und `TRAIN_POWER_PERCENT` (je 125) in
`src/rail_type.h`. Gilt für alle Karten und auch in alten Spielständen. Grenzen von Brücken, Kurven und Gleisarten bleiben.
Host und Mitspieler brauchen denselben Build. Sollwerte in `regression/regression/result.txt` angepasst, ctest 105/105.

`zugtest.py braunschweig`, Gewinn im Mittel der Jahre 2 bis 8 und über vier Zufallsstartwerte, interne Werte:

| Kette | vorher | jetzt |
| --- | --- | --- |
| Erz, 22 Felder | 16.000 | 19.700 |
| Stahl, 157 Felder | 43.800 | 51.800 |
| Kohle, 346 Felder, 5 Felder langer Zug | 27.700 | 32.800 |
| Kohle, 346 Felder, 10 Felder langer Zug | 61.800 | 64.600 |

Der lange Kohlezug gewinnt kaum, vermutlich weil er auf die Förderung wartet (570 t je Zug, rund 1.100 t im Jahr).

## Ausbaustufen der Industrie (Stand 31.12.2026, noch in keinem Release)
Auf Wunsch des Nutzers, weil Werke ab Werk beliebig viel Fracht sofort verarbeiten. C++, gilt auf allen Karten und in alten Spielständen,
Host und Mitspieler brauchen denselben Build. Zahlen in `src/industry.h` (`INDUSTRY_THROUGHPUT_*`).
- Betroffen (`Industry::HasLimitedThroughput`): alle Werke ohne eigene Förderung, auch Kraftwerke. Nicht: Gruben, Höfe, Banken und Werke
  aus NewGRFs mit eigener Lagerlogik.
- Stufe 1 bis 5: 1.000, 2.000, 4.000, 8.000, 16.000 Einheiten je Frachtart und Wirtschaftsjahr. Kleine Werke beginnen auf 1, große auf 2.
- Aufstieg nach einem Jahr mit mindestens 75 % Auslastung, Rückbau um eine Stufe nach zwei Jahren unter 25 %. Es zählt die am besten
  gelieferte Fracht. Nie belieferte Werke behalten ihre Stufe, das angebrochene erste Lieferjahr zählt nicht als schwach. Kein Werk schließt.
- Lager: Bedarf eines halben Jahres, alle 256 Ticks gleichmäßig verarbeitet (`ProcessStockpile`). Ist es voll, nimmt das Werk weiter an, zahlt
  aber nur 25 % und verarbeitet den Überschuss nicht. Ablehnen ginge nicht, sonst pendeln Fahrzeuge beladen.
- Gespeichert in `prod_level` (8, 16, 32, 64, 128; das unterste Bit merkt ein schwaches Jahr), das Spielstandformat bleibt gleich.
- Das Werksfenster zeigt Lager, Stufe und Auslastung, Auf- und Rückbau stehen in den Nachrichten. Ein Wirtschaftsjahr heißt dort „12 Minuten“.
- Bestanden: `stufentest.py` (Aufstieg, Rückbau, Lagergrenze, aus jeder Tonne Erz wird eine Tonne Stahl, volles Lager zahlt gemessen 24,3 %),
  Industrietest auf allen fünf Karten, ctest 105/105, ein Spielstand von vor der Änderung läuft zwei Jahre weiter. Nicht geprüft: Mehrspieler.

Braunschweig, Gewinn im Mittel der Jahre 2 bis 8 und über vier Zufallsstartwerte, interne Werte:

| Kette | vorher | jetzt |
| --- | --- | --- |
| Erz, LKW | 17.800 | 15.500 |
| Stahl, LKW | 38.700 | 32.700 |
| Kohle, LKW | 87.800 | 90.100 |
| Erz, Zug | 19.700 | 22.600 |
| Stahl, Zug | 51.800 | 51.900 |
| Kohle, Zug mit 5 Feldern | 32.800 | 32.800 |
| Kohle, Zug mit 10 Feldern | 64.600 | 64.600 |

Die Unterschiede sind Zufall: Beim LKW förderte die Grube 13 % weniger, der Gewinn je Tonne blieb fast gleich (Erz 18,4 und 18,4, Stahl 57,5 und 55,5).
Eine einzelne Grube (rund 900 bis 1.500 t abgeholt) stößt nie an die Grenze eines großen Werks, erst mehrere Quellen auf einem Werk.

## Einzugsgebiet der Bahnhöfe (Stand 31.12.2026)
`CA_TRAIN` = 5 statt 4 (`src/station_type.h`), auf Wunsch des Nutzers, weil Bahnhöfe mit Fahrgästen leer blieben. Gilt für alle Karten, auch für
Güter und alte Spielstände. Haltestellen 3, Häfen 5 und Flughäfen unverändert. Der Sollwert in `regression/regression/result.txt` ist angepasst.
- Größerer Hebel ist die Bewertung: Im Spielstand lagen Personenbahnhöfe bei 20 bis 32 %, weil ein Zug sie nur alle 20 bis 78 Tage bediente.

## Währung (Stand 31.12.2026)
Standard ist Euro, ein interner Betrag erscheint als das Dreißigfache (`src/currency.cpp`, ab Werk Faktor 2). Nur die Anzeige, das Spiel rechnet wie bisher.
- Die Währung aus Szenario oder Spielstand wird nach dem Laden durch die eigene ersetzt (`src/saveload/afterload.cpp`). Wer in seiner
  `openttd.cfg` noch `currency = GBP` hat, stellt einmal um: Spieleinstellungen → Währung.
- Euro ist schon vor dem Jahr 2000 wählbar.
- Ab 10.000 stehen Beträge in Tausendern („12,4 k€“, „831 k€“), ab einer Million mit einer Nachkommastelle („1,9 Mio. €“), bei allen Währungen (`FormatGenericCurrency` in `src/strings.cpp`).
  Das Euro-Zeichen steht hinter der Zahl.
- Die Fenster für Bahnhof, Haltestelle, Hafen und Flughafen zeigen „Baukosten: ab …“, ohne Abriss und Erdarbeiten. Beim Bahnhof
  nur mit fester Größe, nicht beim Aufziehen. Noch nicht am Bildschirm geprüft (31.12.2026).
- Alle Geldbeträge in dieser Datei sind interne Werte (Anzeige mit ursprünglich Faktor 1 in Pfund). In Euro im Spiel: mal 30.

## Lager an Stationen (Stand 01.01.2027)
Ab Werk sammelten sich Tausende Einheiten an, egal wie klein die Station ist. C++ ist nötig, weil eine NewGRF nur die Bewertung
beeinflussen kann. Alles in `src/station_cmd.cpp`, gilt auf allen Karten und auch in alten Spielständen.
- Kapazität je Frachtart (`GetStationStorage`): 200 + 100 je Stationsfeld, 500 je Lagerhalle, höchstens 32.768. Bohrinseln zählen die Felder des Werks,
  weil man sie nicht ausbauen kann. Eine volle Station nimmt nichts mehr an, „transportiert“ sinkt.
- Umgeladene Fracht darf darüber liegen. Vom Überschuss verschwindet alle 2,5 Tage ein Viertel.
- Schwund im Monat (`GetCargoDecayRate`): Fahrgäste 50 %, Post und Vieh 30 %, Getreide 10 %, Güter 5 %, Wertsachen 0, übrige 1 %.
  Er zählt als verloren, verschlechtert aber die Bewertung nicht. Anteil statt Alter, sonst bräuchte es ein neues Spielstandformat.
- Host und Mitspieler brauchen denselben Build, sonst laufen die Spiele auseinander.
- `lagertest.py` (ein Lkw, eine Haltestelle mit einem Feld): füllt sich bis 300 t und bleibt dort, bestanden.
- Braunschweig, Erz und Stahl zusammen, Gewinn im Mittel der Jahre 2 bis 4 und über vier Zufallsstartwerte, vorher / jetzt:
  Lkw Erz 16.100 / 16.500, Stahl 38.200 / 38.600; Zug Erz 18.700 / 19.300, Stahl 46.500 / 49.100. Der Unterschied ist Zufall.
- Die Tests laufen mit gleichem Build immer genau gleich ab. Zum Vergleichen den Startwert ändern (`_random.state[0]`), nicht wiederholen.
- `umladetest.py [Erz|Fahrgaeste] [--echt]` (umladen auf eine Haltestelle mit einem Feld, die niemand bedient), alle vier Läufe bestanden.
  Bewertung fest auf 100 %: Erz steigt beim Umladen bis 340 t, nach dem Halt der Lkw binnen 30 Tagen auf 300 t, danach in 180 Tagen auf 94,3 %
  (erwartet 94,1 %). Fahrgäste: nach 60 Tagen ohne Zufluss noch 25 % (36 auf 9, erwartet 25 %), höchstens 115 an einer Haltestelle.
- Haltbare Fracht (`IsDurableCargo`: alles außer Fahrgästen, Post und Vieh) verschwindet seit v0.71 nicht mehr wegen schlechter Bewertung, auf Wunsch des
  Nutzers. Die Regel ab Werk ließ an einer Umladestation ohne Abholung (`--echt`) von 195 t Erz in 180 Tagen 44 übrig, jetzt von 297 t in 200 Tagen 272.
- Nicht im Spiel getestet: Mehrspieler, volle Haltestellen mit Fahrgästen.

### Lagerhalle (Stand 01.01.2027, ab v0.71)
Auf Wunsch des Nutzers, Etappe C des Konzepts. Vier Gebäude aus „Industrial Stations Renewal“ (Nummern 112 bis 115, `IsWarehouseSpec`), gebaut über den Knopf
„Lagerhalle“ in den Leisten für Straße, Bahn und Hafen (`src/warehouse_gui.cpp`). Technisch ein Bahnhofsfeld ohne Gleis, das Spielstandformat bleibt gleich.
- 500 Einheiten je Feld und haltbarer Frachtart. Was in die Halle passt, verschlechtert die Bewertung nicht. Fahrgäste, Post und Vieh haben nichts davon.
- Preis 4.950 (149 k€) je Feld plus Räumen, kein Unterhalt (`GetWarehouseBuildCost`). Sie muss an eine eigene Station grenzen, erweitert das Einzugsgebiet nicht und steht
  nicht auf Wasser: Das Meer überflutete eine Testhalle neben einem Hafen. Dynamit entfernt nur das getroffene Feld.
- Die vier Gebäude zählen auch dann als Halle, wenn sie über die normale Bahnhofsauswahl gebaut sind, auch in alten Spielständen.
- Geprüft auf Kopien von Spielständen: Preis, Platz, Abriss, Ablehnung ohne Station, Speichern und Laden. 30.000 Ticks (13,5 Monate) ohne Abholung: Kohle 900 statt 400 t,
  Eisenerz 709 statt 300 t. Netzwerk auf einem Rechner: Mitspieler baut sieben Hallen, rund 45 Sekunden ohne Abweichung.
- Absturz beim ersten Bau mit der Maus (01.01.2027, behoben): `CcWarehouse` fehlte in der Liste `_callback_tuple` (`src/network/network_command.cpp`). Jeder neue Callback
  eines Befehls muss dort stehen. Fenster deshalb in einem Build mit Asserts über `OnPlaceMouseUp` testen, nicht nur den Befehl.
- Danach über das Fenster geprüft: alle drei Leisten, beide Richtungen, Stationsauswahl mit Strg, als Mitspieler im Netzwerk.
- Wie bei normalen Bahnhofsfeldern gilt: Eine Halle über einen eigenen Bahnsteig gezogen ersetzt ihn.
- Nicht geprüft: Wirkung auf den Gewinn.

## Transportkosten (nur `braunschweig*`, Stand 30.12.2026)
Ziel: Verhältnisse näher an der Wirklichkeit, ohne echte Gewinnspannen von wenigen Prozent. Kosten aus Betrieb und Kaufpreis je Tonne
und Feld bei voller Dauerfahrt, Lkw : Zug : Schiff: vorher rund 1 : 0,2 : 0,5, jetzt 1 : 0,2 : 0,15. Echt laut DST-Bericht 1895
(2008) Lkw : Schiff grob 1 : 0,1 bis 0,2.
- Paket „Transportkosten“: Gleisbau × 4 (300 je Feld, Straße 142), Betrieb Züge und Straße × 2, Schiffe × 0,5 (bis 1.2, seitdem wie ab Werk), Güter und Post
  + 20 %, Kohle und Eisenerz − 10 %, Flugzeuge kosten das Doppelte (61.523).
- Eilige Fracht: Bei 25 % Wertverlust kann eine NewGRF höchstens 0,8 % je 10 Tage abziehen, zu wenig. Deshalb 50 % und für Massengut
  60 Perioden (300 Tage) ohne Verlust. Güter verlieren in 100 Tagen rund 14 %, Fahrgäste 11 %, Kohle nichts. Stahl ist unverändert, weil
  Industries seine Nummer verschiebt.
- Fahrgäste und Post haben feste Ziele (`linkgraph.distribution_*` = 2, symmetrisch).

Jahre, bis Strecke und Fahrzeuge verdient sind (Gewinn der Jahre 2 bis 4, je ein Lauf, Fördermengen schwanken):

| Kette | Lkw vorher | Lkw jetzt | Zug vorher | Zug jetzt |
| --- | --- | --- | --- | --- |
| Erz, rund 30 Felder | 2,2 | 3,3 | 4,2 | 6,5 |
| Stahl, rund 160 Felder | 2,2 | 3,1 | 1,9 | 2,8 |
| Kohle, rund 350 Felder | 1,4 | 1,7 | 1,2 | 3,0 |

- Der Kredit von 300.000 reicht nicht mehr für drei Zugstrecken gleichzeitig: `zugtest.py braunschweig` baut nur Erz und Stahl, Kohle
  extra mit `--nur Kohle`.
- Kopie des Spiels zu zweit, viertes Jahr: Straßenfahrzeuge im Mittel 1.151 statt 1.797 (Firma A) und 1.768 statt 2.119 (Firma B),
  Flugzeuge unverändert um 18.000. Beim doppelten Kaufpreis sind das 3,4 Jahre je Flugzeug, ohne den Flughafen.
- Züge bis 10 Felder (`vehicle.max_train_length`). Bahnhöfe dürfen kürzer bleiben: `order.station_length_loading_penalty` ist aus, sonst
  dauert jeder Ladeschritt bei 5 Feldern Überstand 22-mal so lange. Der Überstand belegt aber die Weiche vor dem Bahnhof.
  Ausweichgleise müssen länger als der Zug sein.
- Kohle mit einem Zug, Bahnsteige 3 Felder, Gewinn im Mittel der Jahre 2 bis 4: 3 Felder langer Zug 50.300, 10 Felder 118.700, mit
  Ladestrafe 73.800. Stahl mit zwei Zügen (Bahnsteige 5 Felder): 37.800 bei 5 Feldern, 36.800 bei 10. Lang lohnt sich nur bei großen Mengen.
- Unterhalt für Strecken ist noch nicht entschieden, nicht ohne Absprache einbauen.

### Schiffspreise (Paket 1.3, Stand 31.12.2026, ab v0.7)
Auf Wunsch des Nutzers, weil Schiffe zu viel verdienten: Kauf × 4, Hafen × 16 (4.200), Betrieb wie ab Werk (vorher halb so viel). Gilt für alle
drei Karten mit `newgrf.cfg`. Paket 1.2 bleibt liegen: Spielstände aus v0.5 und v0.6 behalten ihre Preise (mit altem Szenario geprüft).
`schiffsgewinntest.py`, Kohle, Karte Nordsee, je zwei Startwerte. „Jahre“: bis Schiff und halber Bau (zwei Häfen, Werft) verdient sind.
Zum Vergleich Lkw und Züge samt Strecke: 1,9 bis 3,9 Jahre.

| Strecke | Schiff | Gewinn vorher | Gewinn jetzt | Jahre vorher | Jahre jetzt |
| --- | --- | --- | --- | --- | --- |
| 30 Felder | 110 t | 13.200 bis 14.800 | 12.800 | 0,5 bis 0,6 | 2,7 |
| 30 Felder | 360 t | 47.700 bis 53.300 | 45.900 bis 48.700 | 0,4 bis 0,5 | 1,8 bis 2,0 |
| 219 Felder | 110 t | 13.100 | 11.900 | 0,6 | 2,9 |
| 219 Felder | 360 t | 35.700 | 33.900 | 0,6 | 2,6 |
| 331 Felder | 110 t | 6.200 | 5.000 | 1,3 | 7,0 |
| 331 Felder | 360 t | 22.300 | 20.500 | 1,0 | 4,4 |

- Lange Strecken lohnen sich weniger, weil die Schiffe langsam sind und jenseits von 100 Feldern nur 40 % je Feld bezahlt wird.
- Danach bestanden: Industrietest (drei Karten), Schutztest (Braunschweig, Nordsee), Bohrinsel- und Bezahltest, Schiffstest `braunschweig elbe` und
  `nordsee weser`. Flug-, Liefertest (Braunschweig) und Zugtest (Steiermark, Kohle) laufen durch.

### Bezahlung für Waren (Paket 1.2, Stand 30.12.2026, noch in keinem Release)
Ab Werk wächst die Bezahlung endlos mit der Entfernung. Jetzt: Grundbetrag wie für 15 Felder (über die ersten 15 Felder ansteigend),
volle Bezahlung bis 100 Felder, dahinter 40 % je Feld. Der Zeitverlust bleibt. Fahrgäste, Post und Wertsachen unverändert.
- NewGRF-Callback `profit`, kein C++-Code. `tools/preise/bezahltest.py` vergleicht die Beträge im Spiel mit der Formel: bestanden.
- Paket 1.1 bleibt in `media/newgrf/` liegen: Spielstände aus v0.4 laden es und behalten ihre Preise (`bezahltest.py --alt <Szenario>`).

Gewinn im Mittel der Jahre 2 bis 4, je ein Lauf, Fördermengen schwanken. „Jahre“: bis Strecke und Fahrzeuge verdient sind.

| Kette | vorher | jetzt | Jahre vorher | Jahre jetzt |
| --- | --- | --- | --- | --- |
| Erz, LKW, 33 Felder | 8.800 | 18.300 | 2,9 | 1,9 |
| Erz, Zug, 22 Felder | 9.500 | 19.600 | 4,8 | 2,3 |
| Stahl, LKW, 171 Felder | 53.000 | 42.000 | 3,4 | 3,6 |
| Stahl, Zug, 157 Felder | 57.400 | 53.000 | 2,3 | 2,5 |
| Kohle, LKW, 343 Felder | 177.800 | 79.100 | 1,8 | 3,4 |
| Kohle, LKW auf der Autobahn | 237.300 | 108.200 | 1,9 | 3,9 |
| Kohle, Zug mit 10 Feldern | rund 87.000 | 50.500 | 2,0 | 3,5 |

- Der Kohlezug braucht für einen Umlauf gut ein Jahr, jedes vierte Jahr fehlt deshalb eine Lieferung (−7.600). „Jetzt“ ist das Mittel
  aus acht Jahren, „vorher“ daraus geschätzt (drei Jahre mit 118.700, eines ohne). Für ihn mindestens acht Jahre messen.
- Schiff mit 100 Einheiten Kohle: 171 Felder 9.200 statt 11.000, 512 Felder 17.200 statt 31.500. Kosten 299 und 1.108.
- Ein Grundbetrag von 30 Feldern war zu viel: Kurze Erzstrecken mit LKW hatten ihre Kosten schon nach einem Jahr verdient.

## Autobahn (nur `braunschweig*`, Stand 30.12.2026, noch in keinem Release)
Eigener Straßentyp `AUTB` aus dem Paket „Autobahn“ (`tools/autobahn/`, bauen mit `bauen.sh`). Alle Fahrzeuge der Straße dürfen darauf.
Baupreis dreimal Straße (Umbau: Neubau plus Abriss), keine Häuser direkt daneben, Städte bauen sie nicht, Bahnübergänge sind erlaubt.
- Straßen haben im Spiel kein Tempolimit, nur die Fahrzeuge. Der Bonus steht deshalb im C++-Code: `MOTORWAY_SPEED_PERCENT` (150) in
  `src/road_type.h`, angewendet in `GroundVehicle::PowerChanged()`. Der Luftwiderstand richtet sich nach dem höheren Tempo.
- Wegsuche (`SlowRoadCost()` in `yapf_road.cpp`): Andere Straßen kosten die Hälfte mehr, sonst nähmen Fahrzeuge immer den kürzeren Weg.
  Ohne `AUTB` im Spiel und bei Suchen mit begrenzter Entfernung (Depots) bleibt alles wie vorher.
- Grafik: `grafik.py` leitet sie aus den Straßen von OpenGFX2 High Def ab (GPL v2), dunkler, bläulich, durchgehende Linien. Tunnelportale bleiben grau.
- Auswahl: Knopf „Autobahn“ in der Straßenbau-Leiste (Taste 0, `WID_ROT_MOTORWAY`), nicht im Hauptmenü. Auf Karten ohne `AUTB` fehlt er. Er schaltet
  alle Werkzeuge der Leiste um und wählt „Autostraße“, wenn noch kein Werkzeug aktiv ist.
- Direkt über eine Straße ziehen baut sie um (`CmdBuildRoad`, `CmdBuildLongRoad`), auch mit Fahrzeugen darauf: Kreuzungen, Bahnübergänge,
  Durchfahrtshaltestellen, Brücken und Tunnel als Ganzes. Depots und Haltebuchten bleiben. Eine Straße über die Autobahn zu ziehen ändert nichts.
  Straßen der Stadt nur bei genügend Ansehen, fremde Straßen nicht. Host und Mitspieler brauchen denselben Build.
- `autobahntest.py`: direktes Überbauen samt Kostenvoranschlag, Preis, Brücke, Tunnel, Umbau, Tempo (Bus 90 statt 60 km/h), Wegwahl, Zwischenspeicher: bestanden.

`liefertest.py braunschweig --nur <Kette>` ohne und mit `--autobahn`, noch mit der alten Bezahlung (1.1), Gewinn im Mittel der Jahre 2 bis 4, je ein Lauf, Fördermengen schwanken:

| Kette | Straße: LKW, Gewinn | Autobahn: LKW, Gewinn | Umbau der Strecke |
| --- | --- | --- | --- |
| Erz, 33 Felder | 5, 8.800 | 5, 8.700 | 17.300 |
| Stahl, 171 Felder (mit Erz) | 35, 53.000 | 19, 57.700 | 88.900 |
| Kohle, 343 Felder | 61, 177.800 | 53, 237.300 | 177.400 |

Lohnt sich nur auf langen Strecken. Zum Vergleich der Kohlezug mit 10 Feldern: rund 87.000 im langen Mittel bei 178.000 Einsatz, die Autobahn mit
53 LKW braucht rund 459.000.

## Karte erzeugen
Die Python-Umgebung liegt neben dem Repository: `../.venv` (Pakete: `tools/requirements.txt`).

Regionen: `niedersachsen` (1024 × 1024 Felder, zum Entwickeln), `deutschland` (2048 × 2048) und `braunschweig`
(1024 × 512, kleinere Karte für zwei Spieler). Karten dürfen rechteckig sein: `groesse` = (Nord–Süd, West–Ost).
Alle Befehle unten gehen auch mit `braunschweig`; Schiffstest dort nur `elbe`.

```bash
../.venv/bin/python tools/wikidata/staedte_abrufen.py              # --neu fragt Wikidata erneut ab
../.venv/bin/python tools/karte/erzeuge_karte.py niedersachsen     # Höhenkarte, Gewässer, Städte, Vorschau, Prüfung
tools/karte/szenario_bauen.sh niedersachsen 8                      # setzt Wasser im echten Spiel, dann 8 Städteimporte
../.venv/bin/python tools/karte/newgrf_einsetzen.py                # nur für ältere Szenarien oder nach Änderung der NewGRFs
../.venv/bin/python tools/wikidata/industrie_abrufen.py            # Werke und Rohstoffquellen; nach Änderung der Auswahl mit --neu
../.venv/bin/python tools/karte/industrie_bauen.py niedersachsen   # liest <Region>.scn, schreibt <Region>_industrie.scn
../.venv/bin/python tools/wikidata/schutzgebiete_abrufen.py        # Nationalparks und Naturschutzgebiete, mit --neu frisch
../.venv/bin/python tools/karte/wald_bauen.py niedersachsen        # Wald und Schutzgebiete in beide Szenarien, immer zuletzt
../.venv/bin/python tools/karte/skript_einsetzen.py braunschweig_industrie   # Spielskript, nur Braunschweig, nach wald_bauen.py
../.venv/bin/python tools/karte/liefervertragstest.py             # Zahlungen, Speichern und Laden der Lieferverträge
../.venv/bin/python tools/karte/projekttest.py autobahn           # Großprojekte; auch: strasse, schiff
../.venv/bin/python tools/karte/staedtetest.py                    # Stufen und Wachstum der Städte; --ohne zum Vergleich
../.venv/bin/python tools/karte/industrietest.py niedersachsen     # alle Industrien nach drei Jahren noch da, alle Quellen fördern
../.venv/bin/python tools/karte/schutztest.py niedersachsen        # Bauverbot in Schutzgebieten; auch: deutschland
../.venv/bin/python tools/karte/schiffstest.py niedersachsen elbe  # auch: niedersachsen weser, deutschland elbe, deutschland rhein
../.venv/bin/python tools/karte/bohrinseltest.py                  # Öl von den Bohrinseln zu den Raffinerien (nur Nordsee)
../.venv/bin/python tools/karte/schiffsgewinntest.py              # Kosten und Gewinn von Kohleschiffen (nur Nordsee)
../.venv/bin/python tools/karte/flugtest.py braunschweig           # Kosten und Gewinn einer Fluglinie; auch: niedersachsen
../.venv/bin/python tools/karte/wartungstest.py braunschweig       # Wartungsintervall und Fahrt zum entfernten Depot
../.venv/bin/python tools/karte/autobahntest.py                    # Tempo, Wegwahl und Bau der Autobahn (nur Braunschweig)
../.venv/bin/python tools/karte/stufentest.py stufen                # Ausbaustufen der Industrie; auch: leer, danach voll (Bezahlung)
../.venv/bin/python tools/karte/liefertest.py niedersachsen        # auch: deutschland; braucht <Region>_industrie.scn
../.venv/bin/python tools/karte/zugtest.py niedersachsen           # dasselbe mit Zügen; auch: deutschland
../.venv/bin/python tools/karte/netztest.py niedersachsen netz     # auch: getrennt, ausweichen, zweigleisig, uebergang,
                                                                   # dauerbetrieb; Optionen zeigt --help
```

Die vier Schiffstests können gleichzeitig laufen, zusammen dauern sie rund eine Minute.
Für `deutschland` 12 bis 24 Importläufe nehmen; die Ergebnisse schwanken stark.
Nach jedem Neubau die Schiffstests wiederholen.

Drittes und viertes Argument von `szenario_bauen.sh`: Minuten je Kalenderjahr (Voreinstellung 60, im Spiel üblich 12)
und Wertverlust der Fracht in Prozent (Voreinstellung 25, üblich 100). Fünftes: Verteilung von Fahrgästen und Post
(0 = ohne Ziel, 2 = symmetrisch). Sechstes und siebtes: größte Zuglänge und Ladestrafe für überlange Züge (0 = aus).
Für Braunschweig also `szenario_bauen.sh braunschweig 16 20 50 2 10 0`. Mit 0 Läufen ändert das Skript nur diese
Werte und lässt Gelände und Städte, wie sie sind. Danach `industrie_bauen.py` und `wald_bauen.py` wiederholen.

Alles liegt in `tools/karte/ausgabe/`. Die Release-Pakete enthalten die Szenarien schon, zusätzlich kopiert stehen sie doppelt in der Liste.
Für einen eigenen Build `*_industrie.scn` nach `build/scenario/` kopieren.
- Spielbar und im Repository sind nur `<Region>_industrie.scn`. `<Region>.scn` (ohne Industrie) und `<Region>_ohne_staedte.scn` sind Zwischenstufen
  für die Bauskripte und den Schiffstest. Auf Wunsch des Nutzers nur lokal (`tools/.gitignore`), nie ins Repository, Release oder in Spielordner.
- Nach einem frischen Klon fehlen sie. Letzter Stand im Git: `git show a35c71cf85:tools/karte/ausgabe/<Name>.scn > tools/karte/ausgabe/<Name>.scn`.
  Lieber so holen als neu bauen, vor allem `deutschland.scn` (besonders guter Lauf).

### Neue Region (zum Beispiel Österreich)
1. Eintrag in `REGIONEN` in `erzeuge_karte.py`: Mitte in EPSG:3035, Kantenlänge, Kartengröße, Städteauswahl.
2. Städte: Die Abfrage nutzt den deutschen Gemeindeschlüssel (P439). Österreich hat eine eigene
   Gemeindekennziffer (P964), die Abfrage muss dafür erweitert werden.
3. Höhenkacheln und Kontrollstädte für das neue Gebiet ergänzen, Strecken in `schiffstest.py` eintragen.

### Karten `nordsee` und `steiermark` (Stand 31.12.2026)
Auf Wunsch des Nutzers, Maßstab und Regeln wie Braunschweig (NewGRF-Liste `newgrf.cfg`, `szenario_bauen.sh <Region> 16 20 50 2 10 0`).
- `nordsee`: 1024 breit × 512 hoch (360 × 180 km, Ostfriesland bis Lübeck), 146 Orte ab 10.000 Einwohnern, dazu Norderney, Borkum und
  Langeoog. 145 Industrien, die zusätzlichen aus `tools/wikidata/standorte_nordsee.py` (von Hand, nicht einzeln belegt).
- `steiermark`: 512 × 512 (180 × 180 km), 53 Orte ab 5.000 (bei Abstand unter 20 Feldern nur der größere), 66 Industrien aus
  `tools/wikidata/standorte_at.py` (von Hand, nicht einzeln belegt). Städte und Schutzgebiete: `oesterreich_abrufen.py`.
- Auf Wunsch des Nutzers am selben Tag überarbeitet (Steiermark: größere Städte, mehr Rohstoffe; Nordsee: mehr Seehandel, attraktivere Landwirtschaft):
  - Einwohner im Spiel weichen von „echte Einwohner / 100“ ab (`im_spiel` in `REGIONEN`): Nordsee mindestens 150, Steiermark 1,2 · E^0,65.
    Steiermark zusammen 30.803 statt 9.513, Median 418 statt 81.
  - Steiermark ist flacher (`hoechste_m` 9000): Vorher erreichten nur 19 von 41 Quellen ohne Tunnel ein Werk, jetzt alle.
  - Nordsee: 5 Bohrinseln (`_ignore_industry_restrictions` nur für sie), Erz-, Holz- und Kohlehäfen. Hafenwerke stehen höchstens rund vier Felder vom Wasser
    (`AM_UFER` in `industrie_bauen.py`). Höfe, Erz- und viele andere Quellen starten mit doppelter Förderung (`MEHR`, `faktor`).
  - Den Anleger einer Bohrinsel gibt es erst, wenn sie fertig gebaut ist, rund 3.000 Ticks nach Spielbeginn.
- Bestanden auf dem Endstand: Industrie-, Liefer-, Zug- und Lagertest auf beiden Karten; `nordsee` dazu Schutztest, Schiffstest `elbe` und `weser` und
  `bohrinseltest.py` (Öl von allen fünf Inseln, Gewinn je Schiff im Mittel 29.000 bis 62.000 im Jahr).
- Der Zugtest nutzt dort eigene Ketten (`KETTEN_ZUG`). Eisenerz, Seegraben und Trofaiach (Wald) haben ohne Erdarbeiten keinen Platz für einen Bahnhof.
- `schutztest.py steiermark` meldet Fehler: Nur zwei Schutzgebiete, dort kein ebener Platz, also nichts zu prüfen.
- Offen: Der Hof Norden (Nordsee) hat keinen Straßenweg zu einem Werk. An den Raffinerien Lauenburg, Neu Wulmstorf und Ritterhude fand die Test-KI
  ohne Erdarbeiten keinen Hafenplatz. Flugtest fehlt für beide, in der Steiermark auch der Schiffstest. Noch nicht vom Nutzer angespielt.

## Importwege (aus dem Quellcode)
- **Höhenkarte** (`src/heightmap.cpp`): PNG oder BMP, wird auf 8 Bit Graustufen reduziert, höchstens
  8192 Pixel je Seite. 0 = Meer, sonst Stufe `1 + (grau - 1) * heightmap_height / 255`. Nachbarfelder
  unterscheiden sich um höchstens eine Stufe (`FixSlopes`).
- **Städte** (`src/genworld.cpp`, `LoadTownData`): JSON-Liste mit `name`, `population`, `city`, `x`, `y`.
  Nur im Szenario-Editor. `x` und `y` liegen zwischen 0 und 1 (beide ausschließlich).
- **Achsen**: Bei Drehung im Uhrzeigersinn ist `x` die Bildzeile und `y` die Bildspalte. Norden liegt im
  Spiel oben rechts.
- **Grenzen** (`src/town_cmd.cpp`): Name unter 32 Zeichen und eindeutig, 12 Felder Abstand zum Rand,
  Mindestabstand 20 (`town_min_distance`, Manhattan), ebenes Feld. Das Spiel sucht in der Umgebung ein
  passendes Feld, sonst setzt es ein Schild.
- **Flüsse und Seen** (`src/water_cmd.cpp`, `CmdBuildCanal`): keine Importdatei vorgesehen, aber der Editor
  darf Flussfelder in jeder Höhe setzen. Das Feld muss eben sein oder genau in eine Richtung abfallen.
  `import_im_spiel.py` ruft diesen Befehl per gdb im unveränderten Spiel auf.
- **Schiffe** (`src/water_cmd.cpp`, `src/station_cmd.cpp`): Sie fahren nur auf ebenem Wasser. Eine Schleuse
  braucht ein Gefällefeld mit gerader Zufahrt auf beiden Seiten. Ein Hafen braucht einen Hang zum Wasser
  (sonst Ufer anheben) und belegt selbst ein Wasserfeld.
- **Felsen im Meer** (`WaterTileType::ClearRocks`): Das Spiel verteilt sie beim Laden der Höhenkarte zufällig,
  Schiffe kommen nicht hindurch.
- **Zeit** (`src/timer/`): Kalender (Datum, neue Fahrzeuge und Häuser) und Wirtschaft (Produktion, Kosten,
  Bezahlung, Stadtwachstum) laufen getrennt. `economy.timekeeping_units = 1` (Wanduhr) erlaubt andere
  `economy.minutes_per_calendar_year`. Nur Zahlen angeben: Bei Wörtern nimmt das Spiel stillschweigend die
  Voreinstellung. Beide Werte stehen im Szenario. Die Zeiteinheit ist danach fest, die Minuten nicht.
- **Bezahlung** (`src/economy.cpp`): sinkt mit der Fahrzeit. `economy.cargo_aging_rate` (0 bis 250 %) regelt,
  wie schnell. Im laufenden Spiel änderbar.
- **Industrie** (`src/industry_cmd.cpp`, `CmdBuildIndustry`): keine Importdatei. `industrie_im_spiel.py` ruft den
  Befehl per gdb im Editor auf. Fabrik und Stahlwerk brauchen mehr als 14 Felder Abstand voneinander.
  Raffinerie, Stahlwerk und Fabrik schließen, wenn sie fünf Jahre nichts produzieren; `NoClosure` verhindert das.
  Derselbe Abstand gilt zwischen Bergwerk und Kraftwerk, Ölquelle und Raffinerie, Erzmine und Stahlwerk,
  Wald und Sägewerk, Bauernhof und Fabrik.
  Ölquellen können im gemäßigten Klima nur schrumpfen; `NoProductionDecrease` hält ihre Förderung konstant.
- **Bäume** (`src/tree_cmd.cpp`): Beim Laden einer Höhenkarte pflanzt das Spiel keine. `wald_im_spiel.py` schreibt sie
  per gdb in den Kartenspeicher wie `MakeTree()`; ein Befehl je Feld wäre bei über einer Million Feldern zu langsam.
  `construction.extra_tree_placement`: 2 = wachsen und ausbreiten (ab Werk), 0 = wachsen ohne Ausbreitung.
- Kartengröße: 64 bis 4096 Felder je Seite, nur Zweierpotenzen.

## Entscheidungen
- Deutschland: 2048 × 2048 Felder, 900 × 900 km, 439,5 m je Feld. Bei 1024 lägen die Ruhrgebietsstädte zu eng.
- Niedersachsen: 1024 × 1024 Felder, 360 × 360 km, 351,6 m je Feld. Städte ab 20.000 Einwohnern, im Umland
  ab 75.000. Gleicher Code wie Deutschland, dadurch schneller zu testen.
- Braunschweig: 1024 × 512 Felder, 360 × 180 km, Maßstab wie Niedersachsen, Braunschweig in der Mitte, Hamburg und
  Hannover drauf. Städte ab 20.000 Einwohnern (87, ohne Seelze, zu nah an Garbsen), 130 Industrien, davon 92 kleine. Raffinerie Holborn mit
  Koordinate von Hand (`OHNE_WIKIDATA`), sonst hätten die zwei Ölfelder keinen Abnehmer.
- Flughafen kostet dort 43.200 (4 × 3 Felder) statt 5.400 und damit mehr als ein Flugzeug (rund 30.000).
- Betriebskosten der Flugzeuge dort × 4: `flugtest.py`, Braunschweig–Hannover, Gewinn je Flugzeug 7.032 statt rund
  16.000 im Jahr. Im Spiel zu zweit wären aus 23.300 rund 14.900 geworden, je Pfund Kaufpreis so viel wie beim Bus.
- Kalender fünfmal langsamer (60 Minuten je Jahr), in `braunschweig*` 20 Minuten: `szenario_bauen.sh braunschweig 16 20 50 2 10 0`.
  Die Wirtschaft läuft gleich schnell weiter. Fahrzeuge altern nach dem Kalender, dort also dreimal so schnell.
- Wertverlust der Fracht 25 %, sonst machen lange Strecken Verlust. In `braunschweig*` 50 %, siehe „Transportkosten“.
- `deutschland.scn` stammt aus einem besonders guten Lauf (alle Städte ab 92 % der Zielgröße). Ein Neubau mit
  24 Läufen war schlechter. Einstellungen deshalb mit 0 Läufen ändern statt neu bauen.
- Verworfen: Braunschweig mit 200 statt 352 m je Feld (31.12.2026, angespielt). Die weiteren Wege machen nach Ansicht des Nutzers keinen Spaß mehr.
- Projektion EPSG:3035: flächentreu und für ganz Europa geeignet. Höhenkarte und Städte rechnen damit.
- 30 Höhenstufen (Voreinstellung im Spiel), Mittelgebirge gegenüber den Alpen angehoben (Exponent 0,7).
- Einwohner im Spiel = echte Einwohner / 100. Ab 200.000 echten Einwohnern gilt eine Stadt als Großstadt.
- Städteauswahl über den Amtlichen Gemeindeschlüssel (P439). Über den Typ „Stadt“ fehlte Aalen.
- Gewässer ohne C++-Änderung: `gewaesser.py` formt Täler und ebene Seeflächen, das Spiel setzt das Wasser.
  Jeder Fluss läuft bergab bis zum Meer oder Kartenrand. Gefälle liegt nur dort, wo eine Schleuse passt. Zufallsflüsse sind aus
  (`amount_of_rivers = 0`). Wasser kommt vor den Städten, damit diese Brücken bauen.
- Große Ströme sind zwei Felder breit, sonst würde ein Hafen sie versperren. Nebenflüsse bleiben ein Feld breit.
- Mündungen großer Ströme werden zum offenen Meer durchgestochen. In den Höhendaten waren Elbe und Weser
  dort unterbrochen. Felsen bis drei Felder vor der Küste entfernt `import_im_spiel.py`.
- Verworfen: zu kleine Städte nach dem Import mit `CmdExpandTown` vergrößern. Sie sind eingeschlossen und
  wachsen auch damit nicht.
- Verworfen: Gelände um Städte einebnen. Der Vorteil lag im Bereich des Zufalls.
- Industrie kommt nach den Städten und in ein eigenes Szenario (`<Region>_industrie.scn`). Ist der echte Standort
  bebaut oder zu steil, gilt das nächste freie Feld (Umkreis 20 Felder, Rohstoffquellen 30,
  Wälder und Höfe 50).
- Kohlekraftwerke: ab 250 MW und laut Wikidata nicht stillgelegt. Raffinerien, Stahl- und Autowerke stehen als
  feste Liste in `industrie_abrufen.py`, weil die Typangaben in Wikidata zu lückenhaft sind. Autowerk = Fabrik.
- Alle gesetzten Werke sind mit `NoClosure` geschützt. Test in Niedersachsen (letzte Produktion um zehn Jahre
  zurückdatiert, Wirtschaftsart „Original“): nach drei Jahren alle 8 geschützten da, alle 7 ungeschützten weg.

- Rohstoffquellen kommen nach den Werken und weichen ihnen aus. Kohle: 19 Zechen und Tagebaue, auch stillgelegte,
  denn der Steinkohlebergbau endete 2018. Öl: 8 Felder in Niedersachsen. Eisenerz: Erzminen als Importterminals in
  Hamburg, Bremerhaven, Emden und Rotterdam-Europoort (nur Deutschlandkarte, versorgt Duisburg über den Rhein).
- Erzgruben: Konrad, Haverlahwiese, Lengede-Broistedt, Bülten-Adenstedt, Damme und Wohlverwahrt-Nammen, auch
  stillgelegte. Sie versorgen Salzgitter, Peine und Georgsmarienhütte ohne Umweg über die Häfen. In beiden
  Industrie-Szenarien.
- Holz: 37 Wälder und 21 Sägewerke. Wikidata führt unter „Sägewerk“ fast nur alte Mühlen, deshalb stehen die
  Sägewerke an Orten mit großen Säge- und Holzwerkstoffwerken (Auswahl von Hand, Koordinate des Ortes).
- Landwirtschaft: 37 Bauernhöfe, je einer in der Mitte einer Agrarregion. Abnehmer für Getreide und Vieh sind im
  Spiel die Fabriken, hier also die Autowerke.
- Kleine Zentren (30.12.2026, auf Wunsch des Nutzers, weil die Karten zu leer wirkten): 399 weitere Standorte nach Orten in
  `tools/wikidata/kleine_standorte.py`, Koordinate des Ortes aus `staedte.json`. Zuordnung von Ort und Branche von Hand,
  nicht einzeln belegt. Deutschland jetzt 608, Niedersachsen 230, Braunschweig 130 Industrien.
  Kleine Quellen starten mit halber Förderung (`halbieren`), entwickeln sich danach nach den normalen Regeln. Kleine Werke
  beginnen auf Stufe 1, große auf Stufe 2, siehe „Ausbaustufen der Industrie“. Große Standorte blieben am Platz.
- Reihenfolge beim Bauen (`STUFE` in `industrie_bauen.py`): Neues hinten anfügen, dann bleibt Bestehendes am Platz.
- Wald: echte Waldflächen aus Satellitendaten (2022) mit passenden Nadel- und Laubbäumen, 30 % junge Bäume. Bäume auf
  29,8 % der deutschen Landfläche (echt rund 32 %). `<Region>_ohne_staedte.scn` bleibt ohne Wald.
- Schutzgebiete: 16 Nationalparks und 640 Naturschutzgebiete ab 5 km² als Kreise gleicher Fläche, denn Wikidata kennt
  keine Grenzen. Darin alter, dichter Wald, sonst raues Gelände. Schilder für Nationalparks und Gebiete ab 50 km².
- Bauverbot in Schutzgebieten (`IsNatureReserve` in `src/tile_map.h`, `CheckNatureReserve` in `src/landscape.cpp`): für
  Firmen, Städte und neue Industrie; auch Abreißen, Erdarbeiten und Brücken darüber. Erlaubt sind Tunnel darunter,
  Bäume pflanzen, Wasserfelder und Ufer. Im Editor gilt es nicht. Kennzeichen ist die Klimazone 3 (`NatureReserve`) im
  Kartenfeld, das Spielstandformat bleibt gleich. Ein Spiel ohne diese Änderung lädt die Szenarien, kennt aber kein Verbot.
- Um Häuser (8 Felder), Werke (6), Stationen und Straßen gilt kein Verbot (`ABSTAND` in `wald_im_spiel.py`). Schließt ein
  Gebiet ein Werk ein, lässt `wald_bauen.py` einen Korridor offen: Deutschland 3, Niedersachsen 1.
  Geschützt sind 63.554 und 34.455 Felder (Industrie-Szenarien).
- `industrietest.py` über drei Wirtschaftsjahre (30.12.2026): alle Standorte da (608, 230, 130), alle Quellen fördern.
  Drei Lieferketten sind mit Lkw und mit Zügen getestet, siehe „Lieferkettentest“ und „Zugtest“.

### Kohle-Importterminals (nur `braunschweig`, Stand 31.12.2026)
Auf Wunsch des Nutzers, weil Kohle fehlte: drei Kohlebergwerke mit doppelter Förderung dort, wo ein Fluss den Kartenrand erreicht
(`IMPORTHAEFEN` in `industrie_bauen.py`, Felder x/y): Elbmündung 30/30, Aller 300/12, Weser 542/18. Nachgetragen mit
`industrie_bauen.py braunschweig --nur-importhaefen`, alles andere im Szenario blieb. Industrie- und Schutztest bestanden.
- Schiffstest `aller` und `weser` (neu): Weser Westrand–Hann. Münden rund 280 Tage, Aller Westrand–Hannover rund 200, Hannover–Braunschweig
  rund 300 Tage.
- Aller und Oker sind ein Feld breit: Häfen und Werften gehören in ein Kanalbecken daneben, sonst sperren sie den Fluss. Die
  Test-KI gräbt es selbst. Aus manchen Werften im Stichkanal fanden ihre Schiffe nicht hinaus.
- Niedersachsen und Deutschland haben noch keine Importterminals.

## Datenquellen
| Daten | Quelle | Lizenz |
| --- | --- | --- |
| Höhen | NOAA NCEI, ETOPO 2022 15 Arc-Second, doi:10.25921/fd45-gt74 | CC0-1.0 |
| Küsten, Grenzen, Flüsse, Seen | Natural Earth 1:10m | gemeinfrei |
| Wald | NASA, MODIS MCD12Q1 v061 über GIBS, doi:10.5067/MODIS/MCD12Q1.061 | ohne Einschränkung nutzbar |
| Schutzgebiete | Wikidata | CC0 |
| Städte, Industrie | Wikidata (Koordinaten von Thyssenkrupp Duisburg und Holborn Hamburg von Hand) | CC0 |

## Bekannte Einschränkungen
- Beim Import bleiben pro Lauf zufällig einige Städte zu klein, weil das Spiel nach zehn erfolglosen
  Wachstumsversuchen aufgibt. Darum wählt `szenario_bauen.sh` den besten von mehreren Läufen.
- Eng benachbarte Städte werden verschoben, am stärksten Neu-Ulm (9 Felder, rund 4 km).
- `deutschland.png` allein enthält nur die Täler. Wer Städte selbst importieren will, lädt im Editor
  `deutschland_ohne_staedte.scn` (nur lokal).
- Natural Earth enthält nur größere Flüsse und Seen, es fehlt zum Beispiel der Lech. Kanäle fehlen ganz.
- In Tschechien verbinden die Daten zwei Flussgebiete; Moldau und Sázava liegen dort 3 bis 6 Stufen zu tief.
- Schleusen und Häfen baut der Spieler. Die Szenarien enthalten keine.
- Schiffe sind nur auf Rhein, Elbe und Weser getestet, nicht auf Donau, Oder, Main und Nebenflüssen.
- Quer gebaute Depots können einen zwei Felder breiten Strom sperren.
- Einzelne Flächen von Schutzgebieten sind in Wikidata falsch. Sechs davon schließt `schutzgebiete_abrufen.py` aus.
- Mit der Voreinstellung breitet sich der Wald aus: in Niedersachsen in acht Wirtschaftsjahren von 181.000 auf 273.000
  Felder. Ohne Ausbreitung bleibt die Fläche gleich. Die Städte wuchsen mit und ohne Wald gleich gut.
- `<Region>.scn` enthält keine Industrie, nur `<Region>_industrie.scn`.
- Der Wald „Schwarzwald“ steht 17 km neben der Mitte des Gebirges, weil dort alles zu steil ist.
- Erz für 32 Stahlwerke auf der Deutschlandkarte: 5 Häfen und 26 Gruben, die kleinen Gruben fördern wenig. Unbelieferte
  Quellen schrumpfen nach den normalen Spielregeln.
- Das Spiel benennt Industrien nach der nächsten Stadt der Karte, nicht nach dem echten Werk.
- Ohne Koordinate in Wikidata: Audi Neckarsulm, Mercedes Rastatt und Düsseldorf, Porsche Zuffenhausen, Badische Stahlwerke
  Kehl, ArcelorMittal Hamburg. Dort steht jetzt je ein kleiner Standort an der Koordinate der Stadt.
- Kleine Stahlwerke und Raffinerien in Großstädten können bis 11 km neben dem Ort stehen (Hamburg, Lehrte).
- Wikidata vermerkt Stilllegungen lückenhaft; einzelne der 34 großen Kohlekraftwerke können außer Betrieb sein.

## Tests mit den NewGRFs (Stand 28.12.2026, bestanden)
Mit allen zwölf Paketen: Schiffstests (alle vier Strecken), Lieferkettentest und Zugtest (beide Regionen), Netztest
zweigleisig (Niedersachsen), Preis-Erweiterung (beide Regionen, dazu Liefer- und Zugtest in Niedersachsen). Ein neues
Spiel lädt alle zwölf ohne Fehler. Niedersachsen ist mit OpenGFX+ Towns neu gebaut (128 von 128 Städten, 84 Standorte;
Tiefstack 19 und Hansaport 14 Felder vom echten Ort entfernt). In Deutschland blieben Gelände und die 150 Städte
unverändert, nur die 208 Industriestandorte sind neu gesetzt.
Die Tabellen in den folgenden Abschnitten außer den Schiffsfahrzeiten sind **vor** dem Einbau gemessen. Mit den
NewGRFs, Gewinn im vierten Jahr:

| Karte | Kette | Lkw | Gewinn Lkw | Züge | Gewinn Zug |
| --- | --- | --- | --- | --- | --- |
| Niedersachsen | Erz | 7 | 14.213 | 1 | 22.082 |
| Niedersachsen | Stahl | 31 | 64.452 | 2 | 62.610 |
| Niedersachsen | Kohle | 13 | 31.375 | 1 | 28.938 |
| Deutschland | Erz | 5 | 9.918 | 1 | 6.063 |
| Deutschland | Stahl | 25 | 65.830 | 2 | 53.526 |
| Deutschland | Kohle | 5 | 13.221 | 1 | 23.748 |

Mit dem Neubau haben sich auch die zufälligen Fördermengen geändert, die Werte sind deshalb nicht direkt mit den alten
vergleichbar. Nicht wiederholt: übrige Netztests, Bahnübergänge und der Schließungstest. `NoClosure` gilt laut
`industry_cmd.cpp` auch, wenn eine NewGRF die Schließung verlangt.

Mit Wald und Bauverbot (29.12.2026) bestanden: alle vier Schiffstests, Liefer-, Zug- und Schutztest in beiden Regionen.
In sechs Wirtschaftsjahren (Niedersachsen) hat keine Stadt und kein Werk ins Schutzgebiet gebaut. Netztest nicht wiederholt.

Mit den kleinen Zentren (30.12.2026) bestanden: Industrie-, Liefer-, Zug- und Schutztest in allen drei Regionen, Einstellungen und
NewGRFs unverändert. Schiffstests nicht wiederholt, sie nutzen `<Region>.scn`, und das blieb gleich.

Karte `braunschweig` (29.12.2026) bestanden: Schiffstest Hitzacker–Glückstadt (318 Tage), Liefer-, Zug- und Schutztest,
Flughafenpreis. Bestehende Regionen erzeugt `erzeuge_karte.py` nach dem Umbau auf rechteckige Karten bit-identisch.

Vor v0.5 (30.12.2026) bestanden, alle drei Karten: Industrie-, Schutz-, Schiffs- (fünf Strecken), Liefer-, Zug- und Lagertest. Dazu
Wartungs- und Flugtest (Niedersachsen, Braunschweig), Netztest (Niedersachsen: netz, zweigleisig, uebergang; Deutschland: ausweichen),
Umlade-, Autobahn- und Bezahltest, auch mit dem Szenario aus v0.4. ctest 105/105.
- Der Netztest war seit den Zügen bis 10 Felder kaputt (`ZUGLAENGE` fehlte, die Test-KI brach ab), jetzt repariert.
- Netzwerkspiel auf einem Rechner: Server mit Autobahn-Test-KI und zwei Mitspielern, einer steigt mitten im Spiel ein.
  Fünf Minuten (rund 150 Wirtschaftstage) ohne Abweichung. Nicht geprüft: lange Spiele und volle Stationen im Netz.

Vor v0.5.1 (31.12.2026) bestanden, alle drei Karten: Industrie-, Schutz-, Schiffs-, Liefer-, Zug- und Lagertest. Dazu Wartungs- und Flugtest
(Niedersachsen, Braunschweig), Netztest (Niedersachsen: netz, zweigleisig, uebergang), Umlade-, Autobahn- und Bezahltest, ctest 105/105.
Ein Netzwerkspiel wurde nicht wiederholt.

Vor v0.6 (31.12.2026) bestanden: Industrietest auf allen fünf Karten, Schutztest (ohne Steiermark, siehe dort), Schiffstest auf neun Strecken,
Liefer-, Zug- und Lagertest auf allen fünf Karten, Wartungs- und Flugtest (Niedersachsen, Braunschweig), Netztest (Niedersachsen: netz,
zweigleisig, uebergang), Umlade-, Autobahn-, Bezahl- und Stufentest, ctest 105/105. Im Schiffstest `braunschweig aller` finden zwei Schiffe
wie zuvor nicht aus der Werft in Braunschweig, Westrand–Hannover läuft. Ein Netzwerkspiel wurde nicht wiederholt.

Vor v0.7 (01.01.2027) bestanden: Industrietest und Lagertest (Nordsee mit `Getreide`) auf allen fünf Karten, Schutztest (ohne Steiermark, siehe dort), Schiffstest
auf neun Strecken, Liefer- und Zugtest auf allen fünf Karten, Liefervertragstest (drei Karten), Wartungs- und Flugtest (Niedersachsen, Braunschweig), Netztest
(Niedersachsen: netz, zweigleisig, uebergang), Umlade-, Autobahn-, Bohrinsel-, Bezahl- und Stufentest, ctest 109/109. Netzwerkspiel auf einem
Rechner: Server und ein Mitspieler, vier Minuten mit 20 Fahrzeugen ohne Abweichung.

Vor v0.71 (01.01.2027) bestanden: dieselbe Runde wie vor v0.7, dazu Projekttest (Autobahn, Straße, Schiff), Städtetest und Netztest (zweigleisig, `--pendeln --abstand`),
ctest 109/109. Im Schiffstest `braunschweig aller` finden wie bisher zwei Schiffe nicht aus der Werft. Netzwerkspiel auf einem Rechner: ein Mitspieler baut Hallen
und schaltet den Abstand ein, rund 40 Sekunden ohne Abweichung.
- Während der Testrunde nicht bauen: Solange `build/openttd` neu geschrieben wird, scheitern startende Tests. Der Schiffstest meldet dann trotzdem Code 0.

## Auswertung des ersten Spiels zu zweit (29.12.2026)
Knapp 3 Stunden, Niedersachsen, 15 Wirtschaftsjahre, Kalender 1950 bis 1952. Endstand: Firma A 482.939 ohne Kredit,
20 Straßenfahrzeuge und 7 Flugzeuge; Firma B 175.930 bei 70.000 Kredit, 12 Busse.
- Bis Jahr 9 lag Firma B vorn. Dann baute A zwei Flughäfen (zusammen rund 11.000) für die Linie Braunschweig–Hannover.
- Ein Flugzeug brachte rund 23.300 im Jahr bei 30.761 Kaufpreis, ein Bus rund 2.300 bei 4.921.
- Ab Jahr 13 investierte niemand mehr. Keine Züge, 3 von 84 Werken bedient, genutzt wurden rund 110 × 190 Felder.
- Wartungsintervall: Neue Firmen übernehmen es aus der `openttd.cfg` des Spielers (150, gemeint als Tage). Mit Wanduhr
  (`timekeeping_units = 1`) zählt es in Minuten, also praktisch nie. 15 von 27 Fahrzeugen von Firma A standen bei 0 %
  Zuverlässigkeit. Mit 5 (Straße) und 3 Minuten (Flugzeuge) war es nach zwei Wirtschaftsjahren noch eines, der Gewinn
  stieg. Im C++-Code behoben, siehe „Automatische Wartung“. Alte Spielstände behalten ihren Wert, dort stellt jeder
  Spieler um: Einstellungen → Firma. Das gilt auch für vorhandene Fahrzeuge ohne eigenes Intervall.

## Schiffstest (Stand 28.12.2026, bestanden)
`schiffstest.py` lässt eine Test-KI auf einer Kopie des Szenarios Schleusen, Häfen und Depots bauen. Je ein
Schiff pendelt zwischen Nachbarorten, eines fährt die ganze Strecke in eine Richtung.

| Karte | Strecke | Schleusen | Fahrzeit mit SHARK (48 km/h) | vorher (32 km/h) |
| --- | --- | --- | --- | --- |
| Deutschland | Basel–Den Helder | 6 | 1624 Tage | 1757 Tage |
| Deutschland | Dresden–Cuxhaven | 4 | 1096 Tage | 1218 Tage |
| Niedersachsen | Hann. Münden–Bremerhaven | 4 | 836 Tage | 897 Tage |
| Niedersachsen | Wittenberge–Cuxhaven | 2 | 503 Tage | 582 Tage |

Tage sind Wirtschaftstage (je rund 2 Sekunden). Dabei vergeht nur ein Fünftel an Kalendertagen:
gemessen 20 Kalendertage auf 100 Wirtschaftstage, in beiden Regionen.

### Lohnt sich die Fahrt?
Gemessen vor dem Einbau von SHARK: volles Kohleschiff (160 Einheiten, 24 km/h) in eine Richtung, berechnet mit der
Bezahlfunktion des Spiels in Pfund. Die Fahrzeit ist aus der gemessenen Fahrt mit 32 km/h umgerechnet.

| Strecke | Kosten | Einnahme bei Wertverlust 100 % | 50 % | 25 % | 0 % |
| --- | --- | --- | --- | --- | --- |
| Bremen–Bremerhaven | 1.590 | 16.000 | 20.480 | 22.720 | 24.320 |
| Hann. Münden–Bremerhaven | 8.141 | 1.280 | 9.280 | 56.160 | 100.960 |

Der langsamere Kalender ändert daran nichts. Eingestellt sind 25 %. Damit lohnt sich in den vier Schiffstests jede
Teilstrecke für Kohle, Güter und Passagiere. Mit SHARK bleibt auf der Deutschlandkarte Verlust nur auf ganzer Länge
von Basel nach Den Helder mit Gütern oder Passagieren.

Nur für den Test schaltet gdb die Pannen aus und erhöht den Kreditrahmen auf 500 Mio. Mit dem normalen Rahmen geht die
Testfirma auf der Deutschlandkarte unterwegs pleite; das Spiel läuft weiter, der Test meldet dann aber nichts mehr.

## Lieferkettentest (Stand 27.12.2026, bestanden)
`liefertest.py` liest die Karte aus dem Spiel, sucht Straßenwege, und eine Test-KI baut Straßen, Haltestellen und Lkw.
Werte aus dem vierten Wirtschaftsjahr, Geld in Pfund. „Einsatz“ sind Straßenbau und Kaufpreis der Lkw.

| Karte | Kette | Weg | Lkw | Abgeholt | Einsatz | Gewinn der Lkw im Jahr |
| --- | --- | --- | --- | --- | --- | --- |
| Niedersachsen | Erz Haverlahwiese–Salzgitter | 29 Felder | 7 | 1.084 von 1.361 t | 37.151 | 15.472 |
| Niedersachsen | Stahl Salzgitter–Wolfsburg | 147 Felder | 33 | 876 von 1.100 t | 177.059 | 72.728 |
| Niedersachsen | Kohle Bergwerk Ost–Bergkamen | 29 Felder | 7 | 1.189 von 1.492 t | 36.377 | 19.915 |
| Deutschland | Erz Haverlahwiese–Salzgitter | 20 Felder | 3 | 580 von 728 t | 18.802 | 5.324 |
| Deutschland | Stahl Salzgitter–Wolfsburg | 131 Felder | 15 | 465 von 584 t | 87.798 | 33.657 |
| Deutschland | Kohle Bergwerk Ost–Bergkamen | 19 Felder | 5 | 1.077 von 1.352 t | 26.579 | 11.025 |

- Das Stahlwerk macht aus dem Erz Stahl, das Autowerk aus dem Stahl Güter (870 und 445 Einheiten im vierten Jahr).
- Der Gewinn enthält Betriebskosten der Lkw, aber nicht Zinsen und Unterhalt der Haltestellen.
- Nicht getestet: Schiffe zum Werk, die Güter ab Wolfsburg und alle übrigen Werke.
- Die Fördermengen ändern sich zufällig, die Zahlen schwanken deshalb von Lauf zu Lauf.
- Pannen aus. Kreditrahmen normal (300.000); das Konto blieb in allen Gewinnmessungen in Niedersachsen im Plus.

## Zugtest (Stand 27.12.2026, bestanden)
`zugtest.py` baut je Kette eine eingleisige Strecke mit zwei Bahnsteigen und Pfadsignalen an beiden Enden.
Gewinn im Mittel der Wirtschaftsjahre 2 bis 4, weil er je Jahr um ganze Zugfahrten springt. Geld in Pfund,
„Einsatz“ sind Strecke und Fahrzeuge. Die Lkw-Werte sind aus dem Lieferkettentest gleich berechnet.

| Karte | Kette | Weg | Züge | Einsatz Zug | Gewinn Zug | Einsatz Lkw | Gewinn Lkw |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Niedersachsen | Erz | 20 Felder | 1 | 35.092 | 13.092 | 37.151 | 15.226 |
| Niedersachsen | Stahl | 140 Felder | 2 | 86.951 | 73.482 | 177.059 | 73.269 |
| Niedersachsen | Kohle | 17 Felder | 1 | 34.373 | 17.915 | 36.377 | 19.138 |
| Deutschland | Erz | 6 Felder | 1 | 33.487 | 2.691 | 18.802 | 5.160 |
| Deutschland | Stahl | 118 Felder | 2 | 84.245 | 39.433 | 87.798 | 34.523 |
| Deutschland | Kohle | 7 Felder | 1 | 34.402 | 7.059 | 26.579 | 10.943 |

- Die Test-KI kauft die stärkste Lok (A4, 128 km/h). Mit der billigsten (Kirby Paul Tank, 64 km/h) bringt das Erz
  auf der Deutschlandkarte 4.156 im Jahr bei 19.425 Einsatz, der Stahl in Niedersachsen aber nur rund 45.800.
- Kohle mit der billigsten Lok: Niedersachsen 18.507 im Jahr bei 20.295 Einsatz, Deutschland 10.069 bei 20.324.
  Auf kurzen Strecken ist die billige Lok also die bessere Wahl, auf langen die schnelle.
- Die Fördermengen schwanken zufällig: Das Erz in Niedersachsen brachte in einem anderen Lauf 17.370 statt 13.092
  (1.456 statt 1.144 t Förderung). Zug und Lkw liegen dort innerhalb dieser Schwankung.
- Zwei Kohlezüge in Niedersachsen: 25.008 im Jahr bei 61.806 Einsatz, aber auch bis zu 1.976 statt 1.352 t Förderung.
  Ob der zweite Zug sich allein lohnt, ist damit nicht belegt.
- Die Bezahlung hängt an der Entfernung der Bahnhöfe. Auf der Deutschlandkarte liegen Haverlahwiese und Salzgitter
  so nah beieinander, dass Bahnhöfe direkt am Werk kaum Erlös bringen.
- Mit ein bis drei Stahlzügen verglichen (Niedersachsen): zwei bringen am meisten, drei fahren ohne Stau.
- Unterhalt für Gleise ist im Spiel ausgeschaltet (`infrastructure_maintenance`) und deshalb nicht enthalten.
- Bahnübergänge und mehrere Linien: siehe „Netztest“.

## Netztest (Stand 27.12.2026, bestanden)
`netztest.py` lässt Lkw und Züge im selben Spiel fahren.

### Mehrere Linien auf einem Gleis
Stahlzüge aus Salzgitter und Peine fahren nach Wolfsburg, je Linie zwei Züge. Beim gemeinsamen Gleis mündet die
Peiner Strecke ein und nutzt denselben Zielbahnhof. Gewinn beider Linien zusammen, Mittel der Jahre 2 bis 4, in Pfund.

| Karte | Gleise | Davon gemeinsam | Einsatz | Gewinn im Jahr |
| --- | --- | --- | --- | --- |
| Niedersachsen | gemeinsam, eingleisig | 96 Felder | 159.429 | 81.894 |
| Niedersachsen | getrennt | – | 173.609 | 145.863 |
| Niedersachsen | gemeinsam, 3 Ausweichgleise | wie oben | 162.680 | 161.338 |
| Niedersachsen | gemeinsam, zweigleisig | wie oben | 184.754 | 137.573 |
| Deutschland | gemeinsam, eingleisig | 80 Felder | 155.503 | 75.116 |
| Deutschland | getrennt | – | 168.963 | 88.349 |
| Deutschland | gemeinsam, 3 Ausweichgleise | wie oben | 158.724 | 79.834 |
| Deutschland | gemeinsam, zweigleisig | wie oben | 176.790 | 83.525 |

- Alle Züge finden ihr Ziel, keiner blockiert den anderen dauerhaft.
- Unterschiede von rund 10 bis 20 % zwischen getrennt, Ausweichgleisen und zweigleisig liegen im Bereich der zufälligen
  Fördermengen. Sicher ist nur: Alle drei sind klar besser als eingleisig ohne Ausweichgleise (Niedersachsen).
- Das eingleisige Stück hat keine Zwischensignale: Es fährt immer nur ein Zug. Das spart rund 14.000
  beim Bau, kostet in Niedersachsen aber gut 40 % des Gewinns. Mit nur einem Zug je Linie sind es dort 71.545 im Jahr
  bei 94.204 Einsatz.
- Mit reduzierten Pannen in Niedersachsen: eingleisig 58.873, getrennt 122.515, zweigleisig 119.400,
  3 Ausweichgleise 143.070.
- Eingleisig ohne Ausweichgleise höchstens zwei Züge je Linie, siehe „Ausweichgleise“.

### Ausweichgleise
`netztest.py <Region> ausweichen` verteilt Ausweichgleise gleichmäßig zwischen Einmündung und Ziel. Je Richtung ein Gleis,
Einbahn-Pfadsignale am Ende. Zwei Regeln aus Fehlversuchen:
- Züge halten ein Feld vor dem Signal. Ein Ausweichgleis braucht deshalb mehr als Zuglänge, sonst versperrt der wartende
  Zug die Weiche (hier 7 Felder zwischen den Weichen für 5 Felder lange Züge).
- Neben der Weiche darf keine Kurve liegen. Sonst entsteht ein 90-Grad-Knick, und Züge kehren dort endlos um.

**Zugzahl:** Bei n Ausweichgleisen und zwei Linien (drei Bahnhöfe mit je zwei Bahnsteigen) insgesamt weniger als 2n + 4
Züge einsetzen. Dann können nie alle Halteplätze von der Quelle bis zum Ziel gleichzeitig belegt sein. Die Versuche passen dazu:

| Ausweichgleise | Grenze | Lief durch | Blockiert |
| --- | --- | --- | --- |
| 0 | 4 | 4 Züge | 8 Züge |
| 1 | 6 | 4 Züge | 8 Züge |
| 3 | 10 | 8 Züge | 10, 12, 16 Züge |
| 5 | 14 | 8 Züge | – |

Bei 0 Ausweichgleisen liefen 4 Züge trotz der Grenze durch, weil je Linie nur zwei Züge fahren und beide in denselben
Bahnhof passen.

### Zweigleisige Strecke
`doppelgleis.py` plant ein Gleis je Richtung mit Einbahn-Pfadsignalen im Abstand einer Zuglänge. Die Peiner Linie mündet
zweigleisig ein, am Zielbahnhof verbindet ein Gleiskreuz beide Bahnsteige mit beiden Gleisen.

Wie viel Verkehr die Strecke schafft, zeigt `--pendeln`: Die Züge warten nicht auf volle Ladung. Gezählt sind die
Lieferungen beider Linien je Jahr (Mittel der Jahre 2 bis 4).

| Karte | Gleise | 2 Züge je Linie | 4 | 8 |
| --- | --- | --- | --- | --- |
| Niedersachsen | eingleisig | 5 | blockiert | – |
| Niedersachsen | 1 Ausweichgleis | 8 | blockiert | – |
| Niedersachsen | 3 Ausweichgleise | 12 | 14 | blockiert |
| Niedersachsen | 5 Ausweichgleise | – | 16 | – |
| Niedersachsen | zweigleisig | 17 | 34 | 44 |
| Niedersachsen | zweigleisig, 4 Bahnsteige überall | – | 33 | 40 |
| Deutschland | 3 Ausweichgleise | – | 15 | – |
| Niedersachsen | zweigleisig, Durchgangsbahnhof | 16 | 32 | 56 |
| Niedersachsen | zweigleisig, Durchgangsbahnhof mit 4 Bahnsteigen | – | – | 47 |
| Niedersachsen | zweigleisig, zweiter Zielbahnhof | 17 | 34 | 54 |
| Deutschland | zweigleisig | 21 | 42 | 56 |
| Deutschland | zweigleisig, Durchgangsbahnhof | – | 40 | 56 |

- Ab etwa vier Zügen je Linie wächst der Verkehr nicht mehr mit der Zugzahl. Die Züge stauen sich dann vor dem
  Zielbahnhof bis auf die Strecke zurück.
- Vier statt zwei Bahnsteige (`--bahnsteige QUELLE ZIEL`) helfen nicht: Alle Züge müssen durch dasselbe Gleiskreuz, und
  entladen ist schnell. Auch mit sechs Zügen je Linie, die auf volle Ladung warten, änderte sich nichts.
- Durchgangsbahnhof und zweiter Zielbahnhof heben die Grenze in Niedersachsen um rund ein Viertel, siehe unten.
- Bei zwei Linien und der heutigen Stahlmenge lohnt sich zweigleisig gegenüber getrennten Gleisen noch nicht: gleicher
  Gewinn im Rahmen der Schwankung, etwas höherer Einsatz. Der Vorteil kommt mit mehr Zügen oder Linien.
- Die Planung nutzt je Strecke nur zwei Fahrtrichtungen, Umwege um große Hindernisse findet sie nicht.
- Belastungstests (`--pendeln`, `dauerbetrieb`) haben fast unbegrenzt Kredit.

### Durchgangsbahnhof und zweiter Zielbahnhof
Beides am Ziel Wolfsburg und auf der zweigleisigen Strecke.
- `--durchgang`: Die Züge fahren ein, hinten wieder aus und über eine Wendeschleife am Bahnhof vorbei zurück. Platzbedarf
  mit 2 Bahnsteigen: 4 Felder breit, rund 18 Felder lang.
- `--zweiter-zielbahnhof`: Die Peiner Linie zweigt vor dem Ziel wieder ab. Neben dem ersten Bahnhof war am Werk kein
  Platz zum Einbiegen, deshalb darf der zweite bis 4 Felder vom Werk entfernt liegen (Einzugsgebiet).
  Auf der Deutschlandkarte fand die Planung keinen Platz dafür.

Normaler Betrieb mit 2 Zügen je Linie, Gewinn beider Linien, Mittel der Jahre 2 bis 4, in Pfund:

| Karte | Ziel | Einsatz | Gewinn im Jahr |
| --- | --- | --- | --- |
| Niedersachsen | Kopfbahnhof | 184.754 | 137.573 |
| Niedersachsen | Durchgangsbahnhof | 186.925 | 163.561 |
| Niedersachsen | zweiter Zielbahnhof | 189.458 | 132.529 |
| Deutschland | Kopfbahnhof | 176.790 | 83.525 |
| Deutschland | Durchgangsbahnhof | 192.512 | 77.288 |

- Bei so wenigen Zügen liegen die Unterschiede im Bereich der zufälligen Fördermengen. Der Nutzen zeigt sich nur
  unter Last (Tabelle oben).
- Auf der Deutschlandkarte bringt der Durchgangsbahnhof auch unter Last nichts: Dort erreicht schon der Kopfbahnhof
  die Streckengrenze, siehe nächster Abschnitt.

### Grenze der zweigleisigen Strecke: rund 56 Lieferungen im Jahr
Keine Eigenheit der Deutschlandkarte: Niedersachsen erreicht mit Durchgangsbahnhof dieselbe Grenze, nur der Kopfbahnhof
bremst dort schon früher (44). Es fährt dann etwa alle 6,5 Wirtschaftstage ein Zug.
Je eine Größe geändert, sonst zweigleisig mit Durchgangsbahnhof und 12 Zügen je Linie, Lieferungen wie oben gezählt:

| Änderung | Deutschland | Niedersachsen |
| --- | --- | --- |
| keine | 56 | 56 |
| fast nur eine Linie (16 Züge Salzgitter, 1 Zug Peine) | 56 | 54 |
| fast nur eine Linie (1 Zug Salzgitter, 16 Züge Peine) | 56 | 55 |
| Signale alle 2 statt 6 Felder, auch direkt hinter Weichen | 56 | 56 |
| Steigungen ohne Wirkung | 56 | 56 |
| träge Beschleunigung (`train_acceleration_model = 0`) | 33 | 28 |
| zwei Loks je Zug (8 statt 9 Wagen) | 60 | 60 |
| Züge und Bahnsteige 3 statt 5 Felder lang | 66 | 66 |

- Es zählen Beschleunigung und Zuglänge. Naheliegende Erklärung: Wo Züge aus dem Stand anfahren (Bahnhof, Einmündung),
  kann der nächste erst folgen, wenn der vorige seine ganze Länge geräumt hat.
- Der Stau vor der Peiner Einmündung ist nur die Stelle, an der sich das zeigt, nicht die Ursache.
- Mehr Ladung bringt keine der Änderungen: Kurze Züge fassen 100 statt 180 t, zwei Loks lassen 160 t. Laderaum im Jahr:
  6.600, 9.600 und unverändert rund 10.000 t. Zwei Loks senken zudem den Gewinn.
- Für den heutigen Stahl (rund 500 bis 1.400 t im Jahr je Werk) reicht das weit. Wer mehr braucht, baut getrennte
  Gleise mit eigenen Bahnhöfen; unter Last ist das nicht gemessen.

### Bahnübergänge
Unfälle in vier Wirtschaftsjahren, jeweils ein Lkw am Übergang. „–“ heißt nicht gemessen.

| Versuch | Karte | Ohne Pannen | Reduziert | Normal |
| --- | --- | --- | --- | --- |
| Stahl: 2 Züge, bis 61 Lkw, 2 Übergänge | Niedersachsen | 0 | 0 | 0 |
| Stahl: 2 Züge, bis 25 Lkw, 2 Übergänge | Deutschland | 0 | 0 | – |
| Härtetest Kohle: 2 Züge, 30 bis 39 Lkw, 1 Übergang | Niedersachsen | 0 | 2 | 12 |
| Härtetest Kohle: 2 Züge, 30 bis 39 Lkw, 1 Übergang | Deutschland | 0 | 2 | 5 |

- Unfälle gab es nur mit Pannen, vermutlich weil Lkw auf dem Übergang liegen bleiben. Die Szenarien stehen auf
  „reduziert“. Auf dicht befahrenen Straßen deshalb Brücken bauen.
- Im Stahlversuch queren die Züge selten (rund fünf Fahrten im Jahr), im Härtetest etwa viermal so oft.
- Nicht getestet: Bahnübergänge in Städten, Durchgangsbahnhöfe an den Quellen.

## Nächste Schritte
1. Szenario anspielen: Tempo, Entfernungen und Stadtgrößen beurteilen.
2. Umgang mit den Zwillingsstädten (Ulm/Neu-Ulm, Mannheim/Ludwigshafen) festlegen.

## Ideen für später (noch nicht begonnen)
- Häfen, Bahnhöfe und Flughäfen aus Wikidata
- Übriges Europa: gleiche Projektion, größerer Ausschnitt
