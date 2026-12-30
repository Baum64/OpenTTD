# Fest eingebaute NewGRFs

Unveränderte Pakete aus dem offiziellen Inhaltsdienst von OpenTTD (BaNaNaS), geladen am 28.12.2026. Alle stehen unter
der GPL v2; der Lizenztext liegt in jedem Archiv.

| Paket | Version | Autoren | Projektseite |
| --- | --- | --- | --- |
| OpenGFX+ Landscape | 1.1.2 | planetmaker | http://dev.openttdcoop.org/projects/ogfx-landscape |
| OpenGFX+ Trees | 0.8.0 | froix | http://www.tt-forums.net/viewtopic.php?f=26&t=49911 |
| OpenGFX+ Industries | 0.3.5 | planetmaker | http://dev.openttdcoop.org/ogfx-industries |
| OpenGFX+ Stations | 1.0 | EratoNysiad | https://www.tt-forums.net/viewtopic.php?f=67&t=86995 |
| OpenGFX+ Airports | 0.5.0 | planetmaker | https://dev.openttdcoop.org/projects/airportsplus |
| OpenGFX+ Trains | 0.3.0 | planetmaker | http://dev.openttdcoop.org/projects/ogfx-trains |
| OpenGFX+ Road Vehicles | 0.4.1 | planetmaker, Terkhen | http://dev.openttdcoop.org/projects/ogfx-rv |
| OpenGFX+ Towns | 1 | Graion Dilach | https://github.com/GraionDilach/opengfx-towns |
| SHARK Ship Set | 1.0 | EmperorJake | https://www.tt-forums.net/viewtopic.php?f=26&t=89338 |
| Industrial Stations Renewal | 1.0.2 | mart3p, planetmaker | http://www.tt-forums.net/viewtopic.php?f=26&t=27112 |
| Industrial Trackset | 1.5 | EratoNysiad | https://www.tt-forums.net/viewtopic.php?f=67&t=76868 |
| ISR Rail & Road Depots | 0.2 | PaulC | https://www.tt-forums.net/viewtopic.php?f=67&t=59299 |
| ModernGFX | 0.1.0 | cognisanceug | https://github.com/cognisanceug/moderngfx |
| U&GUI | 2.2 | Ufiby | https://www.tt-forums.net/viewtopic.php?f=67&t=84591 |

ModernGFX und U&GUI (geladen am 30.12.2026) sind nur auf der Karte Braunschweig aktiv; dort fehlen dafür OpenGFX+ Landscape, Trees,
Stations, Airports und Towns. ModernGFX ist zu groß für GitHub und wird mit `tools/release/moderngfx_laden.sh` geladen.

BaNaNaS führt Industries mit der Versionsangabe `$VERSION`; Readme und Changelog im Archiv nennen 0.3.5.
Nur der Name dieses Archivs ist deshalb angepasst.

Industrial Trackset: Die Versionen 1.0 und 1.3 stehen unter der GPL v3 und passen nicht zu diesem Projekt.
Vor einem Wechsel der Version die Lizenz prüfen.

„Flughafenpreise“ 1.1 ist ein eigenes Paket dieses Projekts (GPL v2), Quelle in `tools/preise/flughafen/`.
„Transportkosten“ 1.2 ebenso, Quelle in `tools/preise/logistik/`. Version 1.1 liegt nur noch für Spielstände aus v0.4 bei. „Autobahn“ 1.0 ebenso, Quelle in `tools/autobahn/`; ihre Grafik
ist aus ModernGFX 0.1.0 abgeleitet (GPL v2, https://github.com/cognisanceug/moderngfx). Alle drei sind nur auf der Karte
Braunschweig aktiv.

`newgrf.cfg` (Braunschweig) und `newgrf_klassisch.cfg` (übrige Karten) legen Reihenfolge und Prüfsummen fest. Neue Fassung: Archiv austauschen, MD5 dort ändern, dann
`ninja -C build newgrf_files` und `tools/karte/newgrf_einsetzen.py`.
