# Logistikspiel Deutschland (inoffizieller Fork von OpenTTD)

Dieses Projekt bringt echte deutsche Geografie nach [OpenTTD](https://github.com/OpenTTD/OpenTTD): Höhenprofil, Flüsse, Wälder, Städte und Industrie liegen dort, wo sie in Wirklichkeit sind.
Langfristiges Ziel ist ein Logistik- und Infrastrukturspiel, zuerst für Deutschland, später für Europa.

![Vorschau der Niedersachsen-Karte](tools/karte/ausgabe/niedersachsen_vorschau.png)

## Was ist anders als im Original?

| | OpenTTD | Dieses Projekt |
| --- | --- | --- |
| Karten | Zufallskarten, eigene Höhenkarten und Szenarien | zusätzlich fertige Szenarien für Deutschland, Niedersachsen, den Raum Braunschweig, die Nordseeküste und die Steiermark |
| Städte | meist erfundene Namen, zufällige Lage | echte Städte an ihrer echten Position (eng benachbarte leicht verschoben), Einwohnerzahl durch 100 geteilt |
| Gewässer | zufällige Flüsse | echte Flüsse und Seen; Rhein, Elbe und Weser sind schiffbar, sobald der Spieler Schleusen baut |
| Industrie | zufällig verteilt | Kraftwerke, Raffinerien, Stahl- und Autowerke, Bergwerke, Ölfelder, Wälder und Agrarregionen nach echten Standorten |
| Wald | zufällig verteilt | echte Waldflächen nach Satellitendaten mit passenden Nadel- und Laubbäumen, rund 30 % der deutschen Landfläche |
| Naturschutz | keiner | 16 Nationalparks und 640 Naturschutzgebiete, in denen [Bauen verboten](#naturschutzgebiete) ist |
| Kalender | 12 Minuten je Jahr | 60 Minuten je Jahr (Braunschweig, Nordsee, Steiermark: 20), die Wirtschaft läuft gleich schnell weiter |
| Wertverlust der Fracht | 100 % | 25 %, damit sich lange Strecken lohnen (Braunschweig, Nordsee, Steiermark: 50 %, dafür verliert Massengut erst nach etwa 300 Wirtschaftstagen an Wert) |
| Transportkosten (nur Karten Braunschweig, Nordsee, Steiermark) | Gleise halb so teuer wie Straßen, Betrieb sehr billig | Gleise × 4; Betrieb von Zügen und Straßenfahrzeugen × 2; Güter und Post bringen 20 % mehr, Kohle und Eisenerz 10 % weniger; Waren bringen einen Grundbetrag und ab 100 Feldern nur noch 40 % je Feld; Schiffe kosten das Vierfache, Häfen das Sechzehnfache, Flugzeuge das Doppelte, Flughäfen das Achtfache |
| Autobahn (nur Karten Braunschweig, Nordsee, Steiermark) | keine | eigener Straßentyp zum dreifachen Preis; Busse und LKW fahren dort bis zu 50 % schneller und wählen sie, wenn sie damit eher ankommen; Knopf in der Straßenbau-Leiste, lässt sich direkt über vorhandene Straßen ziehen |
| Zuglänge (nur Karten Braunschweig, Nordsee, Steiermark) | bis 7 Felder, überlange Züge laden sehr langsam | bis 10 Felder, auch an kürzeren Bahnhöfen ohne Verzögerung |
| Fahrgäste und Post (nur Karten Braunschweig, Nordsee, Steiermark) | steigen irgendwo aus | haben feste Ziele, etwa gleich viele fahren zurück |
| Grafik und Fahrzeuge | NewGRFs wählt der Spieler selbst | zwölf [NewGRF-Pakete](media/newgrf/README.md) sind eingebaut und in den Szenarien aktiv; auf den Karten Braunschweig, Nordsee und Steiermark dazu größere Symbole (U&GUI), zwei Preispakete und die Autobahn |
| Jahreszeiten | keine | Laub, Wiesen und Felder ändern sich mit dem Kalender, im Winter liegt dünner Schnee; nur Grafik, abschaltbar |
| Städte versorgen | Wachstum nach Zahl der Stationen | Karte Braunschweig: fünf Stufen je Stadt, mit Passagieren, Post und Gütern wächst sie schneller; das Stadtfenster zeigt, was fehlt |
| Lieferverträge | gelegentliche Subventionen | Karte Braunschweig: ein kleiner Vertrag je Firma mit Prämien, ohne Strafen; zu finden in der Chronik |
| Großprojekte | keine | Karte Braunschweig: Mittellandkanal und Autobahn A2 in Etappen, allein oder gemeinsam, mit Prämien und dauerhaftem Wachstum |
| Pulkbildung | nur über Entpulken im Depot | Knopf „Abstand“ je Linie in der Linienübersicht |
| Linienübersicht | nur Listen einzelner Fahrzeuge | Fenster mit Gewinn, Auslastung und Hinweisen je Linie (Strg+L), Fahrzeuge mit einem Klick dazukaufen |
| Deutsche Übersetzung | Original | Rechtschreibung und Kommas korrigiert |
| Kamera | Pfeiltasten | zusätzlich W, A, S und D (Linux und Windows, abschaltbar mit der Einstellung „Karte mit W, A, S und D bewegen“) |
| Tastenbelegung | nur über die Datei `hotkeys.cfg` | einige Tasten ab Werk anders, damit W, A, S und D frei sind; dazu ein Fenster im Spiel (Einstellungsmenü → „Tastenbelegung“), zeigt auch Doppelbelegungen |
| Kaufliste für Fahrzeuge | öffnet mit 3 Zeilen | öffnet mit bis zu 7 Zeilen, wenn genug Fahrzeuge zur Auswahl stehen |
| Größe der Oberfläche (automatisch) | bei 1080 Pixeln Höhe 225 % | 175 %, verdeckt weniger von der Karte; in den Spieloptionen einstellbar |
| Einzugsgebiet der Bahnhöfe | 4 Felder | 5 Felder |
| Verarbeitende Industrie | verarbeitet beliebig viel sofort | fünf Ausbaustufen von 1.000 bis 16.000 Einheiten je Fracht und Wirtschaftsjahr; Werke wachsen bei guter Auslastung und werden nach zwei schwachen Jahren zurückgebaut; ein volles Lager zahlt nur ein Viertel |
| Lager an Stationen | unbegrenzt | 200 Einheiten plus 100 je Stationsfeld und Frachtart, Lagerhallen je 500 für haltbare Fracht; Fahrgäste, Post und Vieh verderben schnell, Massengut kaum (1 % im Monat) |
| Tempo der Züge | wie im Fahrzeugpaket | 25 % höheres Tempo und 25 % mehr Leistung |
| Währung | Pfund | Euro, Beträge dreißigmal so groß angezeigt, Spiel rechnet unverändert; große Beträge kurz in k€ und Mio. €, Baukosten in den Stationsfenstern |
| Hilfetexte | ohne Tasten | nennen die aktuell belegten Tasten der Schaltfläche |
| Wartung | automatisch nur mit Depot in der Nähe; das Intervall kann beim Spielen nach Wanduhr viel zu lang sein | Züge, Straßenfahrzeuge und Schiffe fahren ohne Auftrag zum nächsten Depot, auch wenn es weit weg ist; das Intervall passt bei neuen Firmen zur Zeiteinheit des Spiels |

Kalender, Wertverlust, Zuglänge und Ziele der Fahrgäste sind Einstellungen in den Szenarien. **Am C++-Code sind nur die WASD-Steuerung mit den Ersatztasten, das Fenster für die Tastenbelegung, die Tasten in den Hilfetexten, das Bauverbot in Naturschutzgebieten, die automatische Wartung, Euro als Währung, das größere Einzugsgebiet der Bahnhöfe, das höhere Tempo auf der Autobahn, ihr Bau direkt über Straßen samt Knopf in der Straßenbau-Leiste, das Lager an Stationen samt Lagerhallen, Tempo und Leistung der Züge, die Ausbaustufen der Industrie, die kurze Anzeige großer Beträge, die Baukosten in den Stationsfenstern, die Höhe der Kaufliste, die automatische Größe der Oberfläche, die Jahreszeiten, die Linienübersicht und der automatische Abstand neu oder geändert.**
Neu sind die Szenarien und Werkzeuge in [tools/](tools/), die Pakete in [media/newgrf/](media/newgrf/) und die Projektdokumentation in [CLAUDE.md](CLAUDE.md). Geändert sind außerdem [german.txt](src/lang/german.txt) und drei CMake-Dateien, die die Pakete in den Build übernehmen.
Alle Unterschiede zeigt der [Vergleich der Branches](https://github.com/Baum64/OpenTTD/compare/master...deutschland-karte).

## Karten

| Karte | Größe | Maßstab | Städte |
| --- | --- | --- | --- |
| Deutschland | 2048 × 2048 Felder | rund 440 m je Feld | 150 |
| Niedersachsen und Umland | 1024 × 1024 Felder | rund 350 m je Feld | 128 |
| Raum Braunschweig mit Hamburg und Hannover | 1024 × 512 Felder | rund 350 m je Feld | 87 |
| Nordseeküste mit Hamburg, Bremen und Bremerhaven | 1024 × 512 Felder | rund 350 m je Feld | 146 |
| Steiermark mit Graz | 512 × 512 Felder | rund 350 m je Feld | 53 |

Auf den Karten Nordsee und Steiermark sind kleine Orte größer, als es ihrer Einwohnerzahl entspricht. Die Berge der Steiermark sind flacher als in Wirklichkeit, sonst wären viele Gruben auf der Straße nicht erreichbar.

Die Release-Pakete enthalten alle fünf. Im Spiel unter „Szenario spielen“ laden: `deutschland_industrie`, `niedersachsen_industrie`, `braunschweig_industrie`, `nordsee_industrie` oder `steiermark_industrie`. Nur für einen eigenen Build die Dateien aus [tools/karte/ausgabe/](tools/karte/ausgabe/) nach `build/scenario/` kopieren.

Die Szenarien brauchen die Pakete aus [media/newgrf/](media/newgrf/). Der Build dieses Branches bringt sie mit; für ein anderes OpenTTD die `.tar`-Dateien nach `~/.local/share/openttd/newgrf/` kopieren.

Die Szenarien sind mit einer Entwicklungsversion von OpenTTD 17.0 gespeichert. Am sichersten laufen sie mit dem Spiel aus diesem Branch, siehe [COMPILING.md](COMPILING.md). Andere Versionen kennen das Bauverbot nicht.

### Naturschutzgebiete

In Nationalparks und Naturschutzgebieten dürfen weder Spieler noch Städte bauen, und es entsteht dort keine neue Industrie. Strecken müssen die Gebiete umfahren oder unterqueren.

- **Verboten:** bauen, abreißen, Gelände verändern und Brücken darüber.
- **Erlaubt:** Tunnel darunter, Bäume pflanzen und Bauten auf Wasser und am Ufer.
- **Erkennen:** auf der Weltkarte in der Ansicht „Vegetation“ gelb, dazu als Zeile „Naturschutzgebiet: Bauen verboten“ in der Gebietsinformation. Nationalparks und Gebiete ab 50 km² haben ein Schild.
- **Ausnahmen:** Rund um bestehende Häuser, Werke und Straßen bleibt Platz zum Bauen. Im Szenarieneditor gilt das Verbot nicht.

Die Gebiete sind als Kreise mit der echten Fläche eingezeichnet, weil die Datenquelle keine Grenzen enthält. Aufgenommen sind Naturschutzgebiete ab 5 km².

## Mehrspieler

### Spiel installieren

Am einfachsten geht es mit den fertigen Paketen unter [Releases](https://github.com/Baum64/OpenTTD/releases). Sie enthalten Spiel, Szenarien, NewGRFs und das Grafikpaket OpenGFX2 High Def. Die Pakete sind deshalb mehrere hundert Megabyte groß.

- **Windows (64 Bit):** ZIP-Datei entpacken und `openttd.exe` starten. Das Programm ist nicht signiert, Windows kann deshalb warnen.
- **Linux (64 Bit):** `.tar.xz`-Datei entpacken und im Ordner `./openttd` starten.

**Alle Mitspieler und der Host brauchen dasselbe Release.** Das Spiel vergleicht die Version und lehnt andere ab, auch das normale OpenTTD und selbst gebaute Fassungen anderer Commits.

Die Karte lässt sich mit W, A, S und D bewegen. Geänderte Tasten gegenüber OpenTTD:

| Befehl | Taste | im Original |
| --- | --- | --- |
| Land anheben | E | W |
| Land einebnen | G | E |
| Dynamit | K | D |
| Autogleis | H | A |
| Signale | J | S |
| Auftrag überspringen | Punkt | D |

Wer schon ein normales OpenTTD benutzt hat, behält dessen Tasten und Grafik, denn beide teilen sich das Profil. Die Tasten lassen sich im Einstellungsmenü unter „Tastenbelegung“ zurücksetzen, die Grafik in den Spieleinstellungen wählen.

### Spiel eröffnen (Host)

1. „Mehrspieler“ → „Server starten“, Namen vergeben und als Sichtbarkeit „Nur Einladung“ wählen.
2. „Szenario spielen“ und zum Beispiel `deutschland_industrie` laden.
3. Im Spiel das Fenster „Online-Spieler“ öffnen und den Einladungscode (beginnt mit `+`) weitergeben.

### Beitreten

1. „Mehrspieler“ öffnen und oben einen Spielernamen eintragen, sonst ist kein Beitritt möglich.
2. „Server hinzufügen“ und den Einladungscode eingeben.
3. Server auswählen und „Spiel betreten“. Die Karte überträgt der Host.

Im selben Heimnetz geht es auch über „LAN durchsuchen“. Mit Einladungscode ist meist keine Portfreigabe nötig; wer direkt per IP-Adresse verbinden will, gibt beim Host Port 3979 (TCP) frei.

### Selbst bauen

```bash
git clone -b deutschland-karte https://github.com/Baum64/OpenTTD.git
cd OpenTTD
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo
ninja -C build
cd build && ./openttd
```

- Ohne `-b deutschland-karte` landet man beim unveränderten OpenTTD.
- Nötige Bibliotheken und den Weg für Windows nennt [COMPILING.md](COMPILING.md).
- Dann müssen alle denselben Commit bauen, ohne eigene Änderungen an versionierten Dateien. Der ZIP-Download von GitHub reicht nicht, ihm fehlt die Versionskennung.

## Werkzeuge

- [tools/wikidata/](tools/wikidata/) ruft Städte und Industriestandorte aus Wikidata ab.
- [tools/karte/](tools/karte/) erzeugt daraus Höhenkarten, Gewässer und Szenarien. Testskripte prüfen im echten Spiel, ob Schiffsrouten, Lieferketten und Bahnnetze funktionieren.

Bedienung, Entscheidungen, Testergebnisse und bekannte Einschränkungen stehen in [CLAUDE.md](CLAUDE.md).

## Datenquellen

| Daten | Quelle | Lizenz |
| --- | --- | --- |
| Höhen | NOAA NCEI, ETOPO 2022 15 Arc-Second, [doi:10.25921/fd45-gt74](https://doi.org/10.25921/fd45-gt74) | CC0 1.0 |
| Küsten, Grenzen, Flüsse, Seen | Natural Earth 1:10m | gemeinfrei |
| Städte, Industrie | Wikidata, einzelne Standorte von Hand ergänzt | CC0 1.0 |
| Wald | NASA, MODIS MCD12Q1 v061 über GIBS, [doi:10.5067/MODIS/MCD12Q1.061](https://doi.org/10.5067/MODIS/MCD12Q1.061) | ohne Einschränkung nutzbar |
| Schutzgebiete | Wikidata | CC0 1.0 |
| NewGRF-Pakete | BaNaNaS, Autoren in [media/newgrf/README.md](media/newgrf/README.md) | GPL v2 |

## Verhältnis zu OpenTTD

Dies ist ein privates Projekt und keine offizielle Version. Es entsteht mit Unterstützung von KI (Claude).
Das OpenTTD-Projekt nimmt keine KI-generierten Beiträge an, deshalb bitte nichts von hier dort einreichen und Fehler dieses Projekts nicht dort melden.
Wie das Original steht es unter der [GNU General Public License 2.0](COPYING.md).

Ab hier folgt das unveränderte README von OpenTTD.

---

# OpenTTD

## Table of contents

- 1.0) [About](#10-about)
    - 1.1) [Downloading OpenTTD](#11-downloading-openttd)
    - 1.2) [OpenTTD gameplay manual](#12-openttd-gameplay-manual)
    - 1.3) [Supported platforms](#13-supported-platforms)
    - 1.4) [Installing and running OpenTTD](#14-installing-and-running-openttd)
    - 1.5) [Add-on content / mods](#15-add-on-content--mods)
    - 1.6) [OpenTTD directories](#16-openttd-directories)
    - 1.7) [Compiling OpenTTD](#17-compiling-openttd)
- 2.0) [Contact and community](#20-contact-and-community)
    - 2.1) [Multiplayer games](#21-multiplayer-games)
    - 2.2) [Contributing to OpenTTD](#22-contributing-to-openttd)
    - 2.3) [Reporting bugs](#23-reporting-bugs)
    - 2.4) [Translating](#24-translating)
- 3.0) [Licensing](#30-licensing)
- 4.0) [Credits](#40-credits)

## 1.0) About

OpenTTD is a transport simulation game based upon the popular game Transport Tycoon Deluxe, written by Chris Sawyer.
It attempts to mimic the original game as closely as possible while extending it with new features.

OpenTTD is licensed under the GNU General Public License version 2.0, but includes some 3rd party software under different licenses.
See the section ["Licensing"](#30-licensing) below for details.

## 1.1) Downloading OpenTTD

OpenTTD can be downloaded for free from the [official OpenTTD website](https://www.openttd.org/).

Both 'stable' and 'nightly' versions are available for download:

- most people should choose the 'stable' version, as this has been more extensively tested
- the 'nightly' version includes the latest changes and features, but may sometimes be less reliable

OpenTTD is also available on [Steam](https://store.steampowered.com/app/1536610/OpenTTD/), [GOG.com](https://www.gog.com/game/openttd), and the [Microsoft Store](https://www.microsoft.com/p/openttd-official/9ncjg5rvrr1c). On some platforms OpenTTD will be available via your OS package manager or a similar service.

## 1.2) OpenTTD gameplay manual

OpenTTD has a [community-maintained wiki](https://wiki.openttd.org/), including a gameplay manual and tips.

## 1.3) Supported platforms

OpenTTD has been ported to several platforms and operating systems.

The currently supported platforms are:

- Linux (SDL (OpenGL and non-OpenGL))
- macOS (universal) (Cocoa)
- Windows (Win32 GDI / OpenGL)

Other platforms may also work (in particular various BSD systems), but we don't actively test or maintain these.

### 1.3.1) Legacy support

Platforms, languages and compilers change.
We'll keep support going on old platforms as long as someone is interested in supporting them, except where it means the project can't move forward to keep up with language and compiler features.

We guarantee that every revision of OpenTTD will be able to load savegames from every older revision (excepting where the savegame is corrupt).
Please report a bug if you find a save that doesn't load.

## 1.4) Installing and running OpenTTD

OpenTTD is usually straightforward to install, but for more help the wiki [includes an installation guide](https://wiki.openttd.org/en/Manual/Installation).

OpenTTD needs some additional graphics and sound files to run.

For some platforms these will be downloaded during the installation process if required.

For some platforms, you will need to refer to [the installation guide](https://wiki.openttd.org/en/Manual/Installation).

### 1.4.1) Free graphics and sound files

The free data files, split into OpenGFX for graphics, OpenSFX for sounds and
OpenMSX for music can be found at:

- [OpenGFX](https://www.openttd.org/downloads/opengfx-releases/latest)
- [OpenSFX](https://www.openttd.org/downloads/opensfx-releases/latest)
- [OpenMSX](https://www.openttd.org/downloads/openmsx-releases/latest)

Please follow the readme of these packages about the installation procedure.
The Windows installer can optionally download and install these packages.

### 1.4.2) Original Transport Tycoon Deluxe graphics and sound files

If you want to play with the original Transport Tycoon Deluxe data files you have to copy the data files from the CD-ROM into the baseset/ directory.
It does not matter whether you copy them from the DOS or Windows version of Transport Tycoon Deluxe.
The Windows install can optionally copy these files.

You need to copy the following files:
- sample.cat
- trg1r.grf or TRG1.GRF
- trgcr.grf or TRGC.GRF
- trghr.grf or TRGH.GRF
- trgir.grf or TRGI.GRF
- trgtr.grf or TRGT.GRF

### 1.4.3) Original Transport Tycoon Deluxe music

If you want the Transport Tycoon Deluxe music, copy the appropriate files from the original game into the baseset folder.
- TTD for Windows: All files in the gm/ folder (gm_tt00.gm up to gm_tt21.gm)
- TTD for DOS: The GM.CAT file
- Transport Tycoon Original: The GM.CAT file, but rename it to GM-TTO.CAT

## 1.5) Add-on content / mods

OpenTTD features multiple types of add-on content, which modify gameplay in different ways.

Most types of add-on content can be downloaded within OpenTTD via the 'Check Online Content' button in the main menu.

Add-on content can also be installed manually, but that's more complicated; the [OpenTTD wiki](https://wiki.openttd.org/) may offer help with that, or the [OpenTTD directory structure guide](./docs/directory_structure.md).

### 1.5.1) Social Integration

OpenTTD has the ability to load plugins to integrate with Social Platforms like Steam, Discord, etc.

To enable such integration, the plugin for the specific platform has to be downloaded and stored in the `social_integration` folder.

See [OpenTTD's website](https://www.openttd.org), under Downloads, for what plugins are available.

### 1.6) OpenTTD directories

OpenTTD uses its own directory structure to store game data, add-on content etc.

For more information, see the [directory structure guide](./docs/directory_structure.md).

### 1.7) Compiling OpenTTD

If you want to compile OpenTTD from source, instructions can be found in [COMPILING.md](./COMPILING.md).

## 2.0) Contact and Community

'Official' channels

- [OpenTTD website](https://www.openttd.org)
- [OpenTTD official Discord](https://discord.gg/openttd)
- IRC chat using #openttd on irc.oftc.net [more info about our irc channel](https://wiki.openttd.org/en/Development/IRC%20channel)
- [OpenTTD on Github](https://github.com/OpenTTD/) for code repositories and for reporting issues
- [forum.openttd.org](https://forum.openttd.org/) - the primary community forum site for discussing OpenTTD and related games
- [OpenTTD wiki](https://wiki.openttd.org/) community-maintained wiki, including topics like gameplay guide, detailed explanation of some game mechanics, how to use add-on content (mods) and much more

'Unofficial' channels

- the OpenTTD wiki has a [page listing OpenTTD communities](https://wiki.openttd.org/en/Community/Community) including some in languages other than English


### 2.1) Multiplayer games

You can play OpenTTD with others, either cooperatively or competitively.

See the [multiplayer documentation](./docs/multiplayer.md) for more details.

### 2.2) Contributing to OpenTTD

We welcome contributors to OpenTTD.  More information for contributors can be found in [CONTRIBUTING.md](./CONTRIBUTING.md)

### 2.3) Reporting bugs

Good bug reports are very helpful.  We have a [guide to reporting bugs](./CONTRIBUTING.md#bug-reports) to help with this.

Desyncs in multiplayer are complex to debug and report (some software development skils are required).
Instructions can be found in [debugging and reporting desyncs](./docs/debugging_desyncs.md).

### 2.4) Translating

OpenTTD is translated into many languages.  Translations are added and updated via the [online translation tool](https://translator.openttd.org).

## 3.0) Licensing

OpenTTD is licensed under the GNU General Public License version 2.0.
For the complete license text, see the file '[COPYING.md](./COPYING.md)'.
This license applies to all files in this distribution, except as noted below.

The squirrel implementation in `src/3rdparty/squirrel` is licensed under the Zlib license.
See `src/3rdparty/squirrel/COPYRIGHT` for the complete license text.

The md5 implementation in `src/3rdparty/md5` is licensed under the Zlib license.
See the comments in the source files in `src/3rdparty/md5` for the complete license text.

The fmt implementation in `src/3rdparty/fmt` is licensed under the MIT license.
See `src/3rdparty/fmt/LICENSE.rst` for the complete license text.

The nlohmann json implementation in `src/3rdparty/nlohmann` is licensed under the MIT license.
See `src/3rdparty/nlohmann/LICENSE.MIT` for the complete license text.

The OpenGL API in `src/3rdparty/opengl` is licensed under the MIT license.
See `src/3rdparty/opengl/khrplatform.h` for the complete license text.

The catch2 implementation in `src/3rdparty/catch2` is licensed under the Boost Software License, Version 1.0.
See `src/3rdparty/catch2/LICENSE.txt` for the complete license text.

The icu scriptrun implementation in `src/3rdparty/icu` is licensed under the Unicode license.
See `src/3rdparty/icu/LICENSE` for the complete license text.

The monocypher implementation in `src/3rdparty/monocypher` is licensed under the 2-clause BSD and CC-0 license.
See `src/3rdparty/monocypher/LICENSE.md` for the complete license text.

The OpenTTD Social Integration API in `src/3rdparty/openttd_social_integration_api` is licensed under the MIT license.
See `src/3rdparty/openttd_social_integration_api/LICENSE` for the complete license text.

The atomic datatype support detection in `cmake/3rdparty/llvm/CheckAtomic.cmake` is licensed under the Apache 2.0 license.
See `cmake/3rdparty/llvm/LICENSE.txt` for the complete license text.

## 4.0) Credits

See [CREDITS.md](./CREDITS.md)
