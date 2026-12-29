# Preis-Erweiterung (Entwurf)

Für die Karte Braunschweig durch das Paket in `logistik/` ersetzt, siehe „Transportkosten“ in `CLAUDE.md`. Der Entwurf gilt nur noch
als Versuch für Niedersachsen und Deutschland.

Rückt die Preisverhältnisse näher an die Realität. Der C++-Code bleibt unverändert, die Werte stehen in `preise.nml`.

| Änderung | Faktor |
| --- | --- |
| Bau von Gleisen, Straßen, Brücken und Tunneln | × 4 |
| Kaufpreis der Flugzeuge | × 4 |
| Betriebskosten von Zügen und Lkw | × 2 |
| Bezahlung für Güter und Post | + 20 % |
| Bezahlung für Kohle und Eisenerz | − 10 % |

```bash
../.venv/bin/python tools/preise/preise_einsetzen.py niedersachsen     # baut die Datei, setzt sie in eine Szenariokopie ein
../.venv/bin/python tools/karte/liefertest.py niedersachsen --preise
../.venv/bin/python tools/karte/zugtest.py niedersachsen --preise
```

Die Kopie liegt in `tools/karte/cache/preise_<Region>/`, die Szenarien in `ausgabe/` bleiben unverändert.
Enthält ein Szenario schon andere NewGRFs, bricht das Einsetzen ab, weil es sie entfernen würde.

## Test (Stand 28.12.2026)
Jahre, bis der Einsatz (Strecke und Fahrzeuge) verdient ist. Gewinn im Mittel der Wirtschaftsjahre 2 bis 4, je ein Lauf.

| Karte | Kette | Lkw bisher | Lkw neu | Zug bisher | Zug neu |
| --- | --- | --- | --- | --- | --- |
| Niedersachsen | Erz | 2,4 | 4,0 | 2,7 | 3,2 |
| Niedersachsen | Stahl | 2,4 | 3,8 | 1,2 | 1,7 |
| Niedersachsen | Kohle | 1,9 | 3,8 | 1,9 | 2,3 |
| Deutschland | Erz | 3,6 | 6,8 | 12,4 | 18,3 |
| Deutschland | Stahl | 2,5 | 4,8 | 2,1 | 2,2 |
| Deutschland | Kohle | 2,4 | 7,1 | 4,9 | 7,8 |

- Die Fördermengen schwanken zufällig. Bei den Zügen waren sie mit neuen Preisen teils deutlich höher, der Unterschied zu
  vorher ist dort also eher zu klein angegeben.
- Verworfen: Betriebskosten × 4. Lkw brauchten in Niedersachsen 7 bis 9 Jahre, der Erzzug auf der Deutschlandkarte machte Verlust.
- Nicht getestet: Flugzeuge, Güter, Post, Personenverkehr und das Zusammenspiel mit anderen NewGRFs.
