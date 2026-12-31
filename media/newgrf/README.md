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
| U&GUI | 2.2 | Ufiby | https://www.tt-forums.net/viewtopic.php?f=67&t=84591 |

U&GUI (geladen am 30.12.2026) ist nur auf der Karte Braunschweig aktiv.

BaNaNaS führt Industries mit der Versionsangabe `$VERSION`; Readme und Changelog im Archiv nennen 0.3.5.
Nur der Name dieses Archivs ist deshalb angepasst.

Industrial Trackset: Die Versionen 1.0 und 1.3 stehen unter der GPL v3 und passen nicht zu diesem Projekt.
Vor einem Wechsel der Version die Lizenz prüfen.

„Flughafenpreise“ 1.1 ist ein eigenes Paket dieses Projekts (GPL v2), Quelle in `tools/preise/flughafen/`.
„Transportkosten“ 1.3 ebenso, Quelle in `tools/preise/logistik/`. Die Versionen 1.1 und 1.2 liegen nur noch für Spielstände bis v0.4 und v0.6 bei. „Autobahn“ 1.1 ebenso, Quelle in `tools/autobahn/`; ihre Grafik
ist aus OpenGFX2 High Def 0.9 abgeleitet (GPL v2). Version 1.0 liegt nur noch für Spielstände aus v0.5 bei. Alle drei sind nur auf den Karten
Braunschweig, Nordsee und Steiermark aktiv.

`newgrf.cfg` (Braunschweig) und `newgrf_klassisch.cfg` (übrige Karten) legen Reihenfolge und Prüfsummen fest. Neue Fassung: Archiv austauschen, MD5 dort ändern, dann
`ninja -C build newgrf_files` und `tools/karte/newgrf_einsetzen.py`.
