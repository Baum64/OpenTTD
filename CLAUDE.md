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
../.venv/bin/python tools/karte/erzeuge_karte.py        # Höhenkarte, Städtedatei, Vorschau, Prüfung
tools/karte/szenario_bauen.sh 16                        # 16 Importe im echten Spiel, der beste wird deutschland.scn
```

Danach aus `tools/karte/ausgabe/` nach `~/.local/share/openttd/` kopieren: `deutschland.scn` nach
`scenario/`, `deutschland.png` und `deutschland_staedte.json` nach `scenario/heightmap/`.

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
- Kartengröße: 64 bis 4096 Felder je Seite, nur Zweierpotenzen.

## Entscheidungen
- 2048 × 2048 Felder, 900 × 900 km, 439,5 m je Feld. Bei 1024 lägen die Ruhrgebietsstädte zu eng.
- Projektion EPSG:3035: flächentreu und für ganz Europa geeignet. Höhenkarte und Städte rechnen damit.
- 30 Höhenstufen (Voreinstellung im Spiel), Mittelgebirge gegenüber den Alpen angehoben (Exponent 0,7).
- Einwohner im Spiel = echte Einwohner / 100. Ab 200.000 echten Einwohnern gilt eine Stadt als Großstadt.
- Städteauswahl über den Amtlichen Gemeindeschlüssel (P439). Über den Typ „Stadt“ fehlte Aalen.
- Verworfen: Gelände um Städte einebnen. Der Vorteil lag im Bereich des Zufalls.

## Datenquellen
| Daten | Quelle | Lizenz |
| --- | --- | --- |
| Höhen | NOAA NCEI, ETOPO 2022 15 Arc-Second, doi:10.25921/fd45-gt74 | CC0-1.0 |
| Küsten, Grenzen | Natural Earth 1:10m | gemeinfrei |
| Städte | Wikidata | CC0 |

## Bekannte Einschränkungen
- Beim Import bleiben pro Lauf zufällig einige Städte zu klein, weil das Spiel nach zehn erfolglosen
  Wachstumsversuchen aufgibt. Darum wählt `szenario_bauen.sh` den besten von mehreren Läufen.
- Eng benachbarte Städte werden verschoben, am stärksten Neu-Ulm (9 Felder, rund 4 km).
- Die Flüsse erzeugt OpenTTD zufällig, sie sind nicht echt (`amount_of_rivers`).
- Seen wie der Bodensee fehlen: In der Höhenkarte ist nur Stufe 0 Wasser.
- Das Szenario enthält keine Industrie. Der Editor erzeugt sie nicht von selbst.

## Nächste Schritte
1. Szenario anspielen: Tempo, Entfernungen und Stadtgrößen beurteilen.
2. Entscheiden, ob echte Flüsse und Seen dazukommen (Natural Earth hat beides) oder die Zufallsflüsse aus sollen.
3. Umgang mit den Zwillingsstädten (Ulm/Neu-Ulm, Mannheim/Ludwigshafen) festlegen.

## Ideen für später (noch nicht begonnen)
- Häfen, Bahnhöfe und Flughäfen aus Wikidata
- Industrie nach echten Standorten
- Übriges Europa: gleiche Projektion, größerer Ausschnitt
