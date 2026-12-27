# Logistikspiel Deutschland auf Basis von OpenTTD

Ziel: Logistik- und Infrastrukturspiel mit echten Städten, zuerst Deutschland, später Europa.
Eigener Branch: `deutschland-karte` (abgezweigt von OpenTTD `37bd2743be`, Version 17.0 in Entwicklung).

## Regeln
- Antworten und Dokumentation auf Deutsch. C++-Code nach `CODINGSTYLE.md`.
- C++-Code vorerst nicht ändern. Falls nötig, vorher begründen.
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

## Karte erzeugen
Die Python-Umgebung liegt neben dem Repository: `../.venv` (Pakete: `tools/requirements.txt`).

```bash
../.venv/bin/python tools/wikidata/staedte_abrufen.py   # --neu fragt Wikidata erneut ab
../.venv/bin/python tools/karte/erzeuge_karte.py        # Höhenkarte, Gewässer, Städtedatei, Vorschau, Prüfung
tools/karte/szenario_bauen.sh 16                        # setzt Wasser im echten Spiel, dann 16 Städteimporte
```

Danach aus `tools/karte/ausgabe/` nach `~/.local/share/openttd/` kopieren: `deutschland.scn` und
`deutschland_ohne_staedte.scn` nach `scenario/`, `deutschland.png` und `deutschland_staedte.json` nach `scenario/heightmap/`.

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
- Kartengröße: 64 bis 4096 Felder je Seite, nur Zweierpotenzen.

## Entscheidungen
- 2048 × 2048 Felder, 900 × 900 km, 439,5 m je Feld. Bei 1024 lägen die Ruhrgebietsstädte zu eng.
- Projektion EPSG:3035: flächentreu und für ganz Europa geeignet. Höhenkarte und Städte rechnen damit.
- 30 Höhenstufen (Voreinstellung im Spiel), Mittelgebirge gegenüber den Alpen angehoben (Exponent 0,7).
- Einwohner im Spiel = echte Einwohner / 100. Ab 200.000 echten Einwohnern gilt eine Stadt als Großstadt.
- Städteauswahl über den Amtlichen Gemeindeschlüssel (P439). Über den Typ „Stadt“ fehlte Aalen.
- Gewässer ohne C++-Änderung: `gewaesser.py` formt Täler und ebene Seeflächen, das Spiel setzt das Wasser.
  Jeder Fluss läuft bergab bis zum Meer oder Kartenrand und ist ein Feld breit. Zufallsflüsse sind aus
  (`amount_of_rivers = 0`). Wasser kommt vor den Städten, damit diese Brücken bauen.
- Verworfen: Gelände um Städte einebnen. Der Vorteil lag im Bereich des Zufalls.

## Datenquellen
| Daten | Quelle | Lizenz |
| --- | --- | --- |
| Höhen | NOAA NCEI, ETOPO 2022 15 Arc-Second, doi:10.25921/fd45-gt74 | CC0-1.0 |
| Küsten, Grenzen, Flüsse, Seen | Natural Earth 1:10m | gemeinfrei |
| Städte | Wikidata | CC0 |

## Bekannte Einschränkungen
- Beim Import bleiben pro Lauf zufällig einige Städte zu klein, weil das Spiel nach zehn erfolglosen
  Wachstumsversuchen aufgibt. Darum wählt `szenario_bauen.sh` den besten von mehreren Läufen.
- Eng benachbarte Städte werden verschoben, am stärksten Neu-Ulm (9 Felder, rund 4 km).
- `deutschland.png` allein enthält nur die Täler. Wer Städte selbst importieren will, lädt im Editor
  `deutschland_ohne_staedte.scn`.
- Natural Earth enthält nur größere Flüsse und Seen, es fehlt zum Beispiel der Lech. Kanäle fehlen ganz.
- In Tschechien verbinden die Daten zwei Flussgebiete; Moldau und Sázava liegen dort 3 bis 6 Stufen zu tief.
- Flussfelder mit Gefälle (rund 400) brauchen für Schiffe vermutlich Schleusen. Nicht getestet.
- Das Szenario enthält keine Industrie. Der Editor erzeugt sie nicht von selbst.

## Nächste Schritte
1. Szenario anspielen: Tempo, Entfernungen und Stadtgrößen beurteilen.
2. Schiffsverkehr auf Rhein und Elbe testen (Schleusen, Brückenhöhen).
3. Umgang mit den Zwillingsstädten (Ulm/Neu-Ulm, Mannheim/Ludwigshafen) festlegen.

## Ideen für später (noch nicht begonnen)
- Häfen, Bahnhöfe und Flughäfen aus Wikidata
- Industrie nach echten Standorten
- Übriges Europa: gleiche Projektion, größerer Ausschnitt
